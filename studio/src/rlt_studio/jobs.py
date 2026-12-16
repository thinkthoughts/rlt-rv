"""Bounded background work: one checker job at a time, two reading jobs, a short queue, a time limit, cancellation."""

from __future__ import annotations

import json
import os
import secrets
import signal
import subprocess
import sys
import threading
import time
from collections import deque

from . import backends
from .store import Store, StudioError, now
from .worker import EXECUTING, READING, kill_below

LANES = {"execute": 1, "read": 2}
MAX_WAITING = 8
KEPT = 200
MAX_RESULT = 64 << 20


class Job:
    def __init__(self, kind: str, params: dict, title: str, subject: dict, limit: float, done, failed=None):
        self.id, self.kind, self.params, self.title, self.subject = secrets.token_hex(8), kind, params, title, subject
        self.limit, self.done, self.failed = limit, done, failed
        self.lane = "execute" if kind in EXECUTING else "read"
        self.status, self.error, self.result = "WAITING", None, None
        self.created, self.started, self.finished, self.process = now(), None, None, None
        self.cancelled = False

    def view(self) -> dict:
        return {"id": self.id, "kind": self.kind, "title": self.title, "subject": self.subject, "status": self.status, "runs_checkers": self.lane == "execute",
                "created": self.created, "started": self.started, "finished": self.finished, "error": self.error, "result": self.result}


class Jobs:
    def __init__(self, store: Store):
        self.store, self.lock, self.all, self.closing = store, threading.Condition(), {}, False
        self.waiting = {lane: deque() for lane in LANES}
        for lane, n in LANES.items():
            for _ in range(n):
                threading.Thread(target=self._serve, args=(lane,), daemon=True).start()

    def submit(self, kind: str, params: dict, *, title: str, subject: dict, limit: float, done, failed=None) -> Job:
        """`done(value)` turns the worker's document into the job result (and keeps records); it runs once, on success.
        `failed()` tidies up after a job that started and gave no result."""
        assert kind in EXECUTING or kind in READING
        job = Job(kind, params, title, subject, limit, done, failed)
        with self.lock:
            if self.closing:
                raise StudioError(503, "STOPPING", "Studio is stopping")
            if len(self.waiting[job.lane]) >= MAX_WAITING:
                raise StudioError(429, "BUSY", f"{MAX_WAITING} jobs are already waiting; wait for one to finish or cancel it")
            self.all[job.id] = job
            for old in [i for i, j in self.all.items() if j.finished][:max(0, len(self.all) - KEPT)]:
                del self.all[old]
            self.waiting[job.lane].append(job)
            self.lock.notify_all()
        return job

    def get(self, i) -> Job:
        with self.lock:
            if i not in self.all:
                raise StudioError(404, "NOT_FOUND", "no such job (jobs are kept until Studio stops; records and workspaces stay)")
            return self.all[i]

    def views(self) -> list[dict]:
        with self.lock:
            return [{**j.view(), "result": None} for j in reversed(self.all.values())]

    def cancel(self, i) -> Job:
        job = self.get(i)
        with self.lock:
            job.cancelled = True
            if job.status == "WAITING":
                self.waiting[job.lane].remove(job)
                self._end(job, "CANCELLED", {"code": "CANCELLED", "message": "cancelled before it started"})
                return job
            p = job.process
        if p:
            self._stop(p)
        return job

    def close(self) -> None:
        with self.lock:
            self.closing = True
            running = [j.process for j in self.all.values() if j.process and j.status == "RUNNING"]
            for q in self.waiting.values():
                q.clear()
            self.lock.notify_all()
        for p in running:
            self._stop(p)

    # ------------------------------------------------------------------
    @staticmethod
    def _stop(p: subprocess.Popen) -> None:
        try:
            p.stdin.close()  # the worker ends what it started, then itself
        except OSError:
            pass
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            kill_below(p.pid)
            p.send_signal(signal.SIGKILL)

    @staticmethod
    def _tidy(job: Job) -> None:
        try:
            if job.failed:
                job.failed()
        except OSError:
            pass

    def _end(self, job: Job, status: str, error: dict | None = None, result=None) -> None:
        job.error, job.result, job.finished, job.process = error, result, now(), None
        job.params = {}
        job.status = status

    def _serve(self, lane: str) -> None:
        while True:
            with self.lock:
                while not self.waiting[lane] and not self.closing:
                    self.lock.wait()
                if self.closing:
                    return
                job = self.waiting[lane].popleft()
                job.status, job.started = "RUNNING", now()
            try:
                value = self._run(job)
                result = job.done(value)
                with self.lock:
                    self._end(job, "DONE", None, result)
            except StudioError as exc:
                self._tidy(job)
                with self.lock:
                    self._end(job, "CANCELLED" if job.cancelled else "FAILED", {"code": exc.code, "message": str(exc)})
            except Exception as exc:
                self._tidy(job)
                with self.lock:
                    self._end(job, "FAILED", {"code": getattr(exc, "code", "INTERNAL"), "message": f"{type(exc).__name__}: {exc}"[:1000]})

    def _run(self, job: Job):
        runtime = self.store.root / "runtime"
        out, err = runtime / f"job-{job.id}.json", runtime / f"job-{job.id}.stderr"
        env = backends.environment(self.store, job.params.get("backends") or {})
        try:
            with open(err, "wb") as e:
                p = subprocess.Popen([sys.executable, "-c", "from rlt_studio.worker import main; main()"], env=env, cwd="/", stdin=subprocess.PIPE,
                                     stdout=subprocess.DEVNULL, stderr=e, start_new_session=True, close_fds=True)
            with self.lock:
                job.process = p
                stop = job.cancelled or self.closing
            if stop:
                self._stop(p)
            t0 = time.monotonic()
            try:
                p.stdin.write(json.dumps({"kind": job.kind, "params": job.params, "out": str(out)}, ensure_ascii=False).encode() + b"\n")
                p.stdin.flush()
            except (OSError, ValueError):
                pass
            try:
                p.wait(max(0.1, job.limit - (time.monotonic() - t0)))
            except subprocess.TimeoutExpired:
                self._stop(p)
                raise StudioError(504, "JOB_TIMEOUT", f"stopped after {job.limit:.0f} seconds; nothing was concluded") from None
            finally:
                try:
                    p.stdin.close()
                except OSError:
                    pass
            if job.cancelled:
                raise StudioError(409, "CANCELLED", "cancelled; nothing was concluded")
            if not out.is_file() or out.stat().st_size > MAX_RESULT:
                tail = err.read_bytes()[-1500:].decode("utf-8", "replace")
                raise StudioError(500, "WORKER_FAILED", f"the worker ended without a result (exit {p.returncode}): {tail}")
            doc = json.loads(out.read_bytes())
        finally:
            for f in (out, err):
                if f.exists():
                    os.unlink(f)
        if not doc["ok"]:
            raise StudioError(422, doc["code"], doc["message"])
        return doc["value"]
