"""Writes the five draft 2 schemas and STATUS.json. PROVISIONAL: a format is frozen when Dan approves its digest."""
import hashlib, json, pathlib
HERE = pathlib.Path(__file__).parent
ID, SHA, NSHA = {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$"}, {"type": "string", "pattern": "^[0-9a-f]{64}$"}, {"type": ["string", "null"], "pattern": "^[0-9a-f]{64}$"}
T, N = {"type": "string", "minLength": 1, "maxLength": 8000}, {"type": ["string", "null"], "minLength": 1, "maxLength": 8000}
DATE = {"type": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}$"}
def o(optional=(), **p): return {"type": "object", "additionalProperties": False, "required": [k for k in p if k not in optional], "properties": p}
def a(item, least=0): return {"type": "array", "items": item, "minItems": least, "maxItems": 2000}
def e(*w): return {"enum": list(w)}
POSSESSION = e("REPORTED", "RECEIVED", "INSPECTED")
FILE = o(path={"type": "string", "pattern": "^[A-Za-z0-9_][A-Za-z0-9._-]*(/[A-Za-z0-9_][A-Za-z0-9._-]*)*$"}, sha256=SHA)
S = {
 "claim": ("What was written, where, and under which conventions. It has no field for a status, a verdict or an acceptance.", o(
    id=ID, nature=e("research", "synthetic-control"), text=T, amends_sha256=NSHA,
    source=o(kind=e("own", "publication", "repository", "conversation"), attribution=T, citation=T, version=T, locator=T, sha256=NSHA, wording=e("verbatim", "paraphrase"), may_publish={"type": "boolean"}),
    parts=a(o(id=ID, text=T, kind=e("mathematical", "computational", "physical"), bound=e("none", "lower", "upper", "exact", "interval")), 1),
    conventions=a(o(id=ID, text=T, basis=T)), definitions=a(o(id=ID, term=T, meaning=T)),
    assumptions=a(o(id=ID, kind=e("hypothesis", "axiom-set", "model", "scope"), text=T)),
    statements=a(o(id=ID, system=e("rlt", "lean"), name=N, version=T, text=T, identity={"anyOf": [{"type": "null"}, o(scheme=e("rlt-statement-sha256", "rlt-rv-strict-digest", "source-file-sha256"), value=SHA)]},
                   parts=a(ID, 1), assumptions=a(ID), obligation={"anyOf": [{"type": "null"}, ID]})))),
 "correspondence": ("One person's reading of one formal statement against the written claim. It can neither raise nor lower a kernel verdict.", o(
    id=ID, claim_sha256=SHA, source_version=T, statement=ID, statement_text_sha256=SHA, statement_version=T, date=DATE, supersedes=NSHA,
    reviewer=o(id=ID, name=T, kind=e("person", "model"), role=e("claim-author", "formalization-author", "independent-reader")),
    independence=o(independent={"type": ["boolean", "null"]}, basis=T, recorded_by=T), scope=o(parts=a(ID, 1), left_out=N),
    items=a(o(part=ID, relation=e("SAME", "FORMAL_STRONGER", "FORMAL_WEAKER", "DIFFERENT", "UNMAPPED"), note=T), 1),
    context=a(o(ref=ID, agrees={"type": "boolean"}, note=T)), result=e("FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL"), rationale=T, evidence_refs=a(ID))),
 "evidence": ("Imported results, in the words of the tool that gave them. Imported means: this Studio did not run it.", o(
    claim_sha256=SHA, items=a(o(id=ID, lane=e("proof", "execution", "observation"), statement={"anyOf": [{"type": "null"}, ID]}, parts=a(ID, 1), text=T, native=o(tool=T, status=T),
      strength=e("KERNEL_CHECKED", "CERTIFICATE_CHECKED", "REVIEWED_ARGUMENT", "REPORTED_BY_SOURCE", None), trusts=a(T), run_by=e("claim-author", "developer", "independent"), possession=POSSESSION,
      repository=T, commit={"type": ["string", "null"], "pattern": "^[0-9a-f]{40}$"}, artifact={"anyOf": [{"type": "null"}, o(sha256=SHA, bytes={"type": ["integer", "null"], "minimum": 0}, locator=T, storage=e("embedded", "by-reference", "digest-only"))]}, date=DATE,
      observation={"anyOf": [{"type": "null"}, o(measured_by=T, instrument=e("device", "simulator", "model", "synthetic"), device=N, date={"anyOf": [{"type": "null"}, DATE]}, raw_data_sha256=NSHA, analysis=N, uncertainty=N)]})))),
 "requirements": ("What is still open, and which gate it waits for.", o(
    claim_sha256=SHA, items=a(o(id=ID, text=T, state=e("OPEN", "MET", "OUT_OF_SCOPE"), basis=N, waits_for=N, blocks=a(ID))))),
 "research-record": ("The portable record: a list of files by digest, replays and decisions. It has no overall verdict.", o(
    id=ID, title=T, standing=o(word=e("ACCEPTED", "PROVISIONAL", "NO_DECISION"), note=T), claim=FILE, evidence=FILE, requirements=FILE, reviews=a(FILE), package={"anyOf": [{"type": "null"}, o(path=FILE["properties"]["path"], sha256=SHA, freeze_manifest_sha256=SHA, claim_path=T)]},
    replays=a(o(by=T, relation=e("developer", "independent"), result=e("REPRODUCED", "DIFFERS", "INCOMPLETE"), possession=POSSESSION, native=T, date=DATE, scope=T, reference=T, differences=a(T))),
    acceptance=a(o(decision=e("ACCEPTED", "PARTIAL", "DECLINED"), by=T, date=DATE, scope=T, reference=T)))),
}
files = {}
for k, (d, s) in S.items():
    f = f"rlt-studio/{k}/2-draft"; s["properties"] = {"format": {"const": f}, **s["properties"]}; s["required"] = ["format", *s["required"]]
    b = (json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": f"urn:rlt-studio:{k}:2-draft", "title": f, "description": d, **s}, indent=1) + "\n").encode()
    n = f"{k}-2-draft.schema.json"; (HERE / n).write_bytes(b); files[n] = {"format": f, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "state": "PROVISIONAL"}
sem = (HERE.parent / "SEMANTICS.md").read_bytes()
(HERE / "STATUS.json").write_text(json.dumps({"state": "PROVISIONAL", "frozen": False, "frozen_by": None, "rule": "Frozen only when Dan approves these exact digests.", "semantics": {"path": "SEMANTICS.md", "bytes": len(sem), "sha256": hashlib.sha256(sem).hexdigest()}, "schemas": files}, indent=1) + "\n")
