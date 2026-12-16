"""S02-S06 as a person does them: complete studies in a browser, at desktop and phone width, by mouse and by keyboard.

Needs Playwright for Python and a Chromium (RLT_STUDIO_CHROMIUM names one). Every page is loaded with all other hosts
blocked, and any request to another host, page error or console error fails the test.
RLT_STUDIO_SCREENSHOTS=DIR also keeps pictures of the views.
"""

from __future__ import annotations

import os
import re
import unittest
from pathlib import Path

from common import BACKENDS, RV004, StudioCase, absent, sandbox_missing

SHOTS = os.environ.get("RLT_STUDIO_SCREENSHOTS")
CONTRAST = """() => {
  const ctx = document.createElement('canvas').getContext('2d', {willReadFrequently: true});
  const rgba = (c) => { ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = c; ctx.fillRect(0, 0, 1, 1); return [...ctx.getImageData(0, 0, 1, 1).data]; };
  const lum = ([r, g, b]) => { const f = (v) => { v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }; return .2126 * f(r) + .7152 * f(g) + .0722 * f(b); };
  const bad = [];
  for (const e of document.querySelectorAll('body *')) {
    const own = [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    if (!own || !e.checkVisibility() || e.closest('.hide, .skip, :disabled, option, noscript')) continue;
    let b = e, bg = [0, 0, 0, 0];
    while (b && (bg = rgba(getComputedStyle(b).backgroundColor))[3] < 255) b = b.parentElement;
    const s = getComputedStyle(e), x = lum(rgba(s.color)), y = lum(bg), r = (Math.max(x, y) + .05) / (Math.min(x, y) + .05), px = parseFloat(s.fontSize);
    if (r < (px >= 24 || px >= 18.66 && s.fontWeight >= 700 ? 3 : 4.5)) bad.push([e.textContent.trim().slice(0, 40), r.toFixed(2)]);
  }
  return bad;
}"""
NAMES = """() => [...document.querySelectorAll('button, a[href], input, select, textarea, summary')].filter((e) => e.checkVisibility()).filter((e) => {
  const l = e.labels && [...e.labels].map((x) => x.textContent).join(' ');
  return !(e.getAttribute('aria-label') || l || e.textContent.trim() && !['SELECT', 'TEXTAREA'].includes(e.tagName)); }).map((e) => e.outerHTML.slice(0, 120))"""


class BrowserCase(StudioCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            absent("Playwright for Python is not installed")
        super().setUpClass()
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        try:
            cls.browser = cls.pw.chromium.launch(executable_path=os.environ.get("RLT_STUDIO_CHROMIUM") or None)
        except Exception as exc:
            absent(f"no usable Chromium: {str(exc).splitlines()[0]}")
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.need_kernel()
        self.open()

    def open(self, width=1280, height=900, scheme="light"):
        self.faults = []
        ctx = self.browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme, reduced_motion="reduce")
        self.addCleanup(ctx.close)

        def route(r):
            if r.request.url.startswith(f"http://{self.host}/"):
                return r.continue_()
            self.faults.append(f"request to {r.request.url}")
            return r.abort()
        ctx.route("**/*", route)
        self.page = p = ctx.new_page()
        p.set_default_timeout(30000)
        p.on("pageerror", lambda e: self.faults.append(f"page error: {e}"))
        p.on("console", lambda m: m.type == "error" and not getattr(self, "expecting", False) and self.faults.append(f"console: {m.text}"))
        p.goto(self.url)
        p.wait_for_selector("main h1")
        self.assertNotIn(self.key, p.url)
        return p

    def tearDown(self):
        self.assertEqual(self.faults, [])

    # ------------------------------------------------------------------ as a person
    def go(self, route, heading=None):
        self.page.evaluate("r => { document.querySelector('main').replaceChildren(); location.hash = '#/' + r; dispatchEvent(new HashChangeEvent('hashchange')); }", route)
        self.page.wait_for_selector("main:not([aria-busy]) h1")
        if heading:
            self.assertEqual(self.page.locator("main h1").inner_text(), heading)

    def button(self, name, scope=None):
        return (scope or self.page).get_by_role("button", name=name, exact=True)

    def consent(self, *, trust=0, cancel=False):
        d = self.page.get_by_role("dialog")
        d.wait_for()
        run = d.locator("button[type=submit]")
        self.assertEqual(d.locator("input:checked").count(), 0)  # nothing is ticked beforehand
        self.assertTrue(run.is_disabled())
        if cancel:
            d.get_by_role("button", name="Cancel").click()
            return
        for i in range(trust):
            d.locator("input[name=trust]").nth(i).check()
        self.assertTrue(run.is_disabled())  # trusting subject code is not consent to run
        d.locator("input[name=run]").check()
        run.click()

    def shot(self, name):
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            self.page.evaluate("document.getElementById('activity').replaceChildren()")
            self.page.wait_for_timeout(150)
            self.page.screenshot(path=f"{SHOTS}/{name}.png", full_page=self.page.locator("dialog[open]").count() == 0)

    def register(self, title, name):
        self.go("workspaces", "Workspaces")
        self.page.get_by_role("radio", name=re.compile(title)).check()
        self.page.get_by_label("Workspace name").fill(name)
        self.button("Register").click()
        self.page.wait_for_selector(".steps li.next:has-text('Acquire')")
        self.button("Acquire the example materials").click()
        self.page.wait_for_selector(".steps li.next:has-text('Execute')")

    def finish(self):
        self.button("Reconcile").click()
        self.page.wait_for_selector(".steps li.next:has-text('Freeze')")
        self.button("Freeze").click()
        self.page.wait_for_selector(".steps li.next:has-text('Report')")
        digest = self.page.locator("button.digest", has_text=re.compile(r"^[0-9a-f]{64}$")).inner_text()
        self.button("Write the report").click()
        self.page.wait_for_selector(".steps li.next:has-text('Export')")
        self.button("Export a package").click()
        self.page.get_by_role("link", name="Inspect and replay").wait_for()
        return digest

    def row(self, i):
        return self.page.locator(f"#ob-{i}")


class Studies(BrowserCase):
    def test_arithmetic_from_registration_to_independent_replay(self):  # S03
        p = self.page
        self.register("Thirty as a product of primes", "thirty")
        self.button("Review what will run").click()
        self.consent(cancel=True)
        self.assertEqual(self.get("/api/workspace/thirty")["runs"], [])
        self.button("Review what will run").click()
        p.get_by_role("dialog").wait_for()
        self.shot("02-consent")
        self.consent()
        p.wait_for_selector(".steps li.next:has-text('Reconcile')")
        self.assertIn("not compared", self.row("OB-PROVE").inner_text())
        digest = self.finish()
        self.assertEqual(digest, self.get("/api/workspace/thirty")["freeze"]["manifest_sha256"])
        for i, reg, seen in (("OB-PROVE", "VERIFIED", "VERIFIED"), ("CT-ALTERED", "NOT_VERIFIED", "NOT_VERIFIED"), ("CT-WRONG-GOAL", "STATEMENT_MISMATCH", "STATEMENT_MISMATCH"), ("CT-EXHAUSTED", "NOT_VERIFIED", "NOT_VERIFIED")):
            self.assertEqual(re.sub(r"\s+", " ", self.row(i).locator(".pair").first.inner_text()), f"Registered {reg} Observed {seen}")
        self.row("CT-WRONG-GOAL").locator("summary").click()
        box = self.row("CT-WRONG-GOAL").locator(".registers")
        self.assertEqual(box.locator("[data-register=math] .goal").count(), 0)
        self.assertIn("another statement", box.inner_text())
        self.shot("01-workspace")
        self.row("CT-EXHAUSTED").locator("summary").click()
        self.assertIn("says nothing about the statement's truth", self.row("CT-EXHAUSTED").inner_text())

        p.get_by_role("link", name="Inspect and replay").click()
        p.get_by_label("Manifest digest you received separately").first.fill(digest)
        self.button("Inspect without running").click()
        self.button("Review the replay").wait_for()
        self.assertEqual(p.locator("form").last.get_by_label("Manifest digest you received separately").input_value(), digest)
        self.assertEqual(self.get("/api/workspaces")["replays"], [])
        p.get_by_label("Replay name").fill("thirty-review")
        p.get_by_label("Reviewer").fill("A. Reviewer")
        self.button("Review the replay").click()
        p.get_by_role("dialog").wait_for()
        self.assertIn("independent reviewer", p.get_by_role("dialog").inner_text())
        self.shot("03-reviewer-consent")
        self.consent()
        p.get_by_role("heading", name="Replay thirty-review").wait_for()
        text = p.locator("main").inner_text()
        for t in ("Independent reviewer evidence", "Developer evidence", "same installation and host", "REPRODUCED"):
            self.assertIn(t, text)
        self.shot("04-replay")
        self.go("evidence/workspace/thirty")
        self.assertIn("It is not independent acceptance", p.locator("main").inner_text())
        kinds = {k: p.locator(f"[data-kind={k}]").inner_text() for k in ("mathematical", "computational", "physical")}
        self.assertIn("30 = (2 × 3) × 5", kinds["mathematical"])
        self.assertNotIn("CT-", kinds["mathematical"])
        self.assertIn("RECORDED_NOT_ESTABLISHED", kinds["physical"])
        self.assertIn("None in this workspace", kinds["computational"])
        p.get_by_label("Manifest digest you kept elsewhere").fill("0" * 64)
        self.expecting = True
        self.button("Check integrity").click()
        p.get_by_role("alert").wait_for()
        self.assertIn("MANIFEST_MISMATCH", p.get_by_role("alert").inner_text())
        p.get_by_label("Manifest digest you kept elsewhere").fill(digest)
        self.button("Check integrity").click()
        p.get_by_text("The manifest is the one you kept").wait_for()
        self.shot("05-evidence")

    def test_lean_without_and_with_selected_checkers(self):  # S04
        if not BACKENDS["oxilean"] or not BACKENDS["nanoda"]:
            absent("OxiLean and the pinned Nanoda are needed")
        for s in ("oxilean", "nanoda"):
            self.cli("backend", "register", s, BACKENDS[s])
        p = self.page
        self.register("One Lean theorem", "five")
        p.get_by_role("checkbox", name=re.compile("^OxiLean")).wait_for()
        self.assertEqual(p.locator("fieldset input[value=oxilean]:checked, fieldset input[value=nanoda]:checked").count(), 0)
        self.button("Review what will run").click()
        p.get_by_role("dialog").wait_for()
        self.assertEqual(p.get_by_role("dialog").get_by_text("Will stay unresolved").count(), 6)
        self.consent()
        p.wait_for_selector(".steps li.next:has-text('Reconcile')")
        self.button("Reconcile").click()
        p.get_by_text("Optional and not met: OX-PASS").wait_for()
        self.assertIn("UNAVAILABLE", self.row("OX-PASS").inner_text())
        p.get_by_role("checkbox", name=re.compile("^OxiLean")).check()
        p.get_by_role("radio", name=re.compile("^Nanoda, pinned")).check()
        self.button("Review what will run").click()
        p.get_by_role("dialog").wait_for()
        self.assertIn(self.chosen("oxilean")["oxilean"], p.get_by_role("dialog").inner_text())
        self.assertEqual(p.get_by_role("dialog").get_by_text("Will stay unresolved").count(), 0)
        self.consent()
        p.wait_for_selector(".steps li.next:has-text('Reconcile')")
        self.button("Reconcile").click()
        p.wait_for_selector(".steps li.next:has-text('Freeze')")
        self.assertIn("SATISFIED", self.row("EN-COMPARE").inner_text())
        self.row("OX-SORRY").locator("summary").click()
        self.assertIn("Normalized outcomes", self.row("OX-SORRY").inner_text())
        self.go("workspaces/five/runs")
        self.assertIn("run-0002", p.locator("main").inner_text())

        self.go("compare", "Compare")
        p.get_by_label("First export").select_option("fixture:simple_add.invalid-term.ndjson")
        p.get_by_label("Second export").select_option("fixture:simple_add.invalid-term.ndjson")
        self.shot("06-compare")
        self.button("Compare the structure").click()
        p.get_by_role("heading", name="Structural correspondence").wait_for()
        self.assertEqual(re.sub(r"\s+", " ", p.locator(".pair").first.inner_text()), "Structural correspondence CORRESPONDS Proof replay NOT_RUN This comparison checks no proof.")
        self.go("compare")
        p.get_by_label("First export").select_option("fixture:upstream.ProjRecIndexed.ndjson")
        form = p.locator("form", has=p.get_by_role("heading", name="Proof replay"))
        form.get_by_role("checkbox", name=re.compile("OxiLean")).check()
        form.get_by_role("radio", name=re.compile("pinned")).check()
        self.button("Review what will run", form).click()
        self.consent()
        p.get_by_role("heading", name="Disagreements and failures (3)").wait_for()
        t = p.get_by_role("region", name="Outcomes by declaration").first.inner_text()
        for x in ("native", "verified", "normalized", "PASS", "error", "ERROR", "Option::unwrap"):
            self.assertIn(x, t)
        self.shot("07-disagreement")

    def test_software_comparison_with_separate_subject_trust(self):  # S05
        if why := sandbox_missing():
            absent(f"isolation sandbox: {why}")
        p = self.page
        self.register("The wheel30 correction", "wheel")
        self.button("Review what will run").click()
        self.consent(trust=1)
        p.wait_for_selector(".steps li.next:has-text('Reconcile')")
        self.finish()
        self.row("OB-WHEEL30").locator("summary").click()
        t = self.row("OB-WHEEL30").inner_text()
        self.assertIn("Blast radius of the correction", t)
        self.assertIn("wheel30.py +1 −1", t)
        self.assertEqual(self.rows(self.get("/api/workspace/wheel"))["OB-WHEEL30"]["stable"]["assessment_sha256"], RV004)
        self.shot("08-blast-radius")


class Views(BrowserCase):
    def prove(self, case):
        p = self.page
        self.go("prove", "Prove")
        p.get_by_label("Start from").select_option(label=case)
        self.button("Review the request").click()
        self.consent()
        p.wait_for_selector(".registers")
        return {k: p.locator(f"[data-register={k}]").inner_text() for k in ("conv", "expr", "math", "phys")}

    def test_prove_cases(self):  # S02
        p = self.page
        r = self.prove("A statement that has a proof")
        self.assertEqual((r["conv"], r["expr"], r["math"].split("\n")[0], r["phys"]), ("NAT-DEC, axioms PEANO-ARITH", "30 = 2 × 3 × 5", "30 = (2 × 3) × 5", "none recorded"))
        self.shot("09-proof")
        self.button("Replay this certificate").click()
        self.consent()
        p.get_by_role("heading", name="Certificate replay").wait_for()
        self.assertEqual(p.locator("[data-register=math] .goal").inner_text(), "30 = (2 × 3) × 5")
        for case, words in (("A certificate with one altered step", "A rejected proof is no refutation"), ("A valid proof of another statement", "a valid proof, of another statement"), ("A search that ends without a proof", "says nothing about whether the statement is true")):
            r = self.prove(case)
            self.assertIn("none established", r["math"], case)
            self.assertEqual(p.locator("[data-register=math] .goal").count(), 0)
            self.assertIn(words, p.locator("main").inner_text())
        r = self.prove("A conditional statement")
        self.assertIn("ESTABLISHED_UNDER_ASSUMPTIONS", r["math"])
        self.assertIn("assuming comm", r["conv"])

    def test_reading_points(self):  # S06
        p = self.page
        p_id = self.done("proof", {"written": "30 = 2 × 3 × 5", "convention": "NAT-DEC", "axiom_set": "PEANO-ARITH"})["record"]
        self.go("readings", "Reading points")
        self.button("Fill in a synthetic example").click()
        self.button("Keep the reading").click()
        a = p.locator("[data-reading]", has=p.get_by_role("heading", name="Thirty spokes"))
        a.wait_for()
        self.assertIn("none linked", a.locator("[data-register=math]").inner_text())
        self.assertIn("thirty spokes", a.locator("[data-register=phys]").inner_text())
        self.assertIn("No kernel result establishes it", a.locator("[data-register=phys]").inner_text())
        self.assertIn("Proof status of this reading: none", re.sub(r"\s+", " ", a.inner_text()))
        self.go(f"readings/new/{p_id}")
        p.get_by_label("Title").fill("Linked")
        p.get_by_label("What you observed").fill("<img src=x onerror=alert(1)> **text**")
        self.button("Keep the reading").click()
        b = p.locator("[data-reading]", has=p.get_by_role("heading", name="Linked"))
        b.wait_for()
        self.assertEqual(b.locator("[data-register=math] .goal").inner_text(), "30 = (2 × 3) × 5")
        self.assertIn("Proof status of this reading: none", re.sub(r"\s+", " ", b.inner_text()))
        self.assertIn("<img src=x onerror=alert(1)> **text**", b.inner_text())
        self.assertEqual(b.locator("img").count(), 0)
        self.shot("10-readings")

    def test_audit(self):
        p = self.page
        self.make("arithmetic", "aud", upto="reconcile")
        self.go("audit/registered/aud/CT-WRONG-GOAL", "Audit")
        t = p.locator("main").inner_text()
        for x in ("Registered expectation", "Observed outcome", "Artifact identity", "Proof replay", "Identity of the result", "Open obligations", "Source fidelity"):
            self.assertIn(x, t)
        self.shot("11-audit")
        rid = self.done("proof", {"written": "30 = 2 × 3 × 5", "convention": "NAT-DEC", "axiom_set": "PEANO-ARITH"})["record"]
        self.go("audit/saved")
        p.get_by_label("Saved result").first.fill(__import__("json").dumps(self.get(f"/api/proofs/{rid}")["result"]["audit"]))
        self.button("Check its identity").click()
        s = p.get_by_label("Identity of the saved result")
        s.wait_for()
        self.assertIn("“VERIFIED”", s.inner_text())
        self.assertIn("NOT_RUN", s.inner_text())
        self.assertEqual(p.locator(".registers").count(), 0)  # a digest fills no register

    def test_system_and_files(self):
        p = self.page
        self.go("system", "System")
        self.assertIn("Found on this machine, not used", p.locator("main").inner_text())
        self.button("Review the diagnosis").click()
        self.consent()
        p.get_by_role("region", name="Diagnosis").wait_for()
        self.shot("12-system")
        self.make("evidence", "f", upto="acquire")
        self.go("workspaces/f/artifacts")
        p.get_by_role("button", name="inputs/record/audit.json").click()
        p.get_by_role("dialog").wait_for()
        self.assertIn("rlt-audit/1", p.get_by_role("dialog").inner_text())
        with p.expect_download() as d:
            p.get_by_role("dialog").get_by_role("button", name="Save").click()
        self.assertEqual(Path(d.value.path()).read_bytes(), (self.root / "workspaces/f/inputs/record/audit.json").read_bytes())
        p.keyboard.press("Escape")
        self.assertEqual(p.get_by_role("dialog").count(), 0)

    def test_every_view_fits_reads_and_names_its_controls(self):  # S06
        self.make("arithmetic", "all")
        self.make("lean", "lean", upto="reconcile")
        self.done("proof", {"written": "30 = 2 × 3 × 5", "convention": "NAT-DEC", "axiom_set": "PEANO-ARITH"})
        self.wait(self.post("/api/structure", {"left": {"fixture": "simple_add.solution.ndjson"}, "right": {"fixture": "simple_add.challenge-redefined.ndjson"}, "profile": "kernel"}))
        self.post("/api/readings", {"title": "r", "observation": "o", "label": "π"})
        pkg = self.get("/api/packages")["packages"][0]["id"]
        routes = ["workspaces", "workspaces/all", "workspaces/all/runs", "workspaces/all/artifacts", "workspaces/all/files", "workspaces/all/history", "workspaces/all/amend", "workspaces/lean", "prove", "prove/proof-0001",
                  "audit", "audit/claim", "audit/saved", "compare", "compare/structure-0001", "evidence", "evidence/workspace/all", f"evidence/package/{pkg}", "readings", "system"]
        for width, scheme, text in ((1280, "light", 100), (1280, "dark", 100), (390, "light", 100), (320, "dark", 100), (390, "dark", 150)):
            p = self.open(width, 800, scheme)  # `text`: a reader's larger type, in per cent; also stands for wider fonts
            p.evaluate("t => { document.documentElement.style.fontSize = `${t}%`; }", text)
            for r in routes:
                with self.subTest(r, width=width, scheme=scheme, text=text):
                    self.go(r)
                    p.evaluate("document.querySelectorAll('details').forEach((d) => { d.open = true; })")
                    self.assertLessEqual(p.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
                    self.assertEqual(p.evaluate(CONTRAST), [])
                    self.assertEqual(p.evaluate(NAMES), [])
                    self.assertEqual(p.locator("h1").count(), 1)
            if SHOTS and width == 390 and text == 100:
                for r, n in (("workspaces/all", "13-phone-workspace"), ("prove/proof-0001", "14-phone-proof")):
                    self.go(r)
                    self.shot(n)
            if SHOTS and scheme == "dark" and width == 1280:
                for r, n in (("workspaces", "15-dark-workspaces"), ("prove/proof-0001", "16-dark-proof")):
                    self.go(r)
                    self.shot(n)

    def test_theme_choice_is_kept(self):
        p = self.page
        bg = lambda: p.evaluate("getComputedStyle(document.body).backgroundColor")
        light = bg()
        self.button("Use dark mode").click()
        dark = bg()
        self.assertNotEqual(light, dark)
        p.reload()
        p.wait_for_selector("main h1")
        self.assertEqual(bg(), dark)
        self.button("Use light mode").click()
        self.assertEqual(bg(), light)

    def test_keyboard_only(self):  # S06: a proof, without a pointer
        p = self.page
        p.keyboard.press("Tab")
        self.assertEqual(p.evaluate("document.activeElement.textContent"), "Skip to the content")
        p.keyboard.press("Enter")
        self.assertEqual(p.evaluate("document.activeElement.id"), "main")
        p.evaluate("document.activeElement.blur(); document.querySelector('.brand').focus()")
        p.keyboard.press("Tab")
        p.keyboard.press("Tab")
        self.assertNotEqual(p.evaluate("getComputedStyle(document.activeElement).outlineStyle"), "none")
        p.keyboard.press("Enter")
        p.get_by_role("heading", name="Prove", exact=True).wait_for()
        for _ in range(60):
            p.keyboard.press("Tab")
            if p.evaluate("document.activeElement.textContent") == "Review the request":
                break
        p.keyboard.press("Enter")
        d = p.get_by_role("dialog")
        d.wait_for()
        for _ in range(40):
            p.keyboard.press("Tab")
            if p.evaluate("document.activeElement.name") == "run":
                break
        p.keyboard.press("Space")
        p.keyboard.press("Tab")
        self.assertEqual(p.evaluate("document.activeElement.textContent"), "Run")
        p.keyboard.press("Enter")
        p.wait_for_selector(".registers")
        self.assertEqual(p.evaluate("document.activeElement.id"), "main")

    def test_phone_navigation_and_missing_key(self):
        p = self.open(390, 800)
        self.assertFalse(p.get_by_role("link", name="System").is_visible())
        self.button("Views").click()
        p.get_by_role("link", name="System").click()
        p.get_by_role("heading", name="System", exact=True).wait_for()
        self.assertFalse(p.get_by_role("link", name="Prove").is_visible())
        self.expecting = True
        p.evaluate("sessionStorage.clear()")
        p.goto(f"http://{self.host}/")
        p.reload()
        p.get_by_role("heading", name="Open Studio with its own address").wait_for()


if __name__ == "__main__":
    unittest.main()
