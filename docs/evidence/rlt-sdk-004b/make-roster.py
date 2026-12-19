import json
C = []
def c(i, gate, desc, base, cand, kind="control"):
    C.append({"id": i, "gate": gate, "kind": kind, "description": desc, "expected": {"baseline": base, "candidate": cand}})
# ---------------- B1 strict JSON
c("B1-01","B1","requirements.json source: mandatory true then false (duplicate key); rlt-rv import requirements","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-02","B1","requirements.json source: mandatory false then true (reverse order)","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-03","B1","checks.json naming one requirement twice: failing check then passing check; import checks","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-04","B1","checks.json naming one requirement twice: passing check then failing check (reverse order)","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-05","B1","checks.json with a duplicated key nested inside one check definition (argv twice)","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-06","B1","compliance.json claim with status FAIL then PASS","ACCEPTED_LAST_WINS","CLAIMS_REFUSED:COMPLIANCE_DUPLICATE_KEY")
c("B1-07","B1","compliance.json claim with status PASS then FAIL (reverse order)","ACCEPTED_LAST_WINS","CLAIMS_REFUSED:COMPLIANCE_DUPLICATE_KEY")
c("B1-08","B1","compliance.json with the top-level 'claims' list given twice","ACCEPTED_LAST_WINS","CLAIMS_REFUSED:COMPLIANCE_DUPLICATE_KEY")
c("B1-09","B1","custom adapter JSON with a duplicated key; import submission --adapter FILE","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-10","B1","workspace independent/results.json given a duplicated key; reconcile --cached","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-11","B1","workspace-held requirements registry edited to carry a duplicated key; reconcile","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-12","B1","reports/reconciliation.json given a duplicated key; report","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-13","B1","requirements source with NaN, Infinity or 1e999","ACCEPTED_NONFINITE","REFUSED_EXIT2:JSON_NONFINITE")
c("B1-14","B1","truncated (malformed) requirements source","REFUSED_EXIT2:INVALID_JSON","REFUSED_EXIT2:INVALID_JSON")
c("B1-15","B1","legitimate finite non-integer number where the contract admits one (check timeout 30.0) is accepted","ACCEPTED","ACCEPTED")
c("B1-16","B1","every committed JSON/NDJSON file under examples/, tests/data/, spec/, formal/ and package data parses under the strict reader","N/A","ALL_PARSE")
c("B1-18","B1","correspondence outcomes document (--left-outcomes) naming one declaration twice (FAIL then PASS) [amendment 001]","ACCEPTED_LAST_WINS","REFUSED_EXIT2:JSON_DUPLICATE_KEY")
c("B1-17","B1","reader inventory: every registered ingress reader uses the strict reader; documented exceptions only","N/A","INVENTORY_MATCHES")
# ---------------- B2 roster binding
c("B2-01","B2","P-006 scenario: roster replaced after INCOMPLETE; reconcile with --expect-requirements of the original roster","USAGE_ERROR","REFUSED_EXIT2_BEFORE_EXECUTION")
c("B2-02","B2","both pins correct: reconcile proceeds and records roster_binding BOUND with expected and observed digests","USAGE_ERROR","BOUND")
c("B2-03","B2","malformed pins (short, non-hex, uppercase hex) refused","USAGE_ERROR","REFUSED_EXIT2")
c("B2-04","B2","pinned roster, then a requirement removed (missing entry)","USAGE_ERROR","REFUSED_EXIT2_BEFORE_EXECUTION")
c("B2-05","B2","pinned roster, then a requirement added (extra entry)","USAGE_ERROR","REFUSED_EXIT2_BEFORE_EXECUTION")
c("B2-06","B2","pin matches a roster whose bytes carry a duplicated requirement id","USAGE_ERROR","REFUSED_EXIT2_BEFORE_EXECUTION")
c("B2-07","B2","checks changed under --expect-checks","USAGE_ERROR","REFUSED_EXIT2_BEFORE_EXECUTION")
c("B2-08","B2","--expect-checks given while no checks registry exists","USAGE_ERROR","REFUSED_EXIT2")
c("B2-09","B2","only --expect-requirements while checks exist: proceeds, recorded PARTIAL, printed as not roster-bound","USAGE_ERROR","PARTIAL")
c("B2-10","B2","no pins: reconciliation.json and assessment bytes identical to the baseline's for the same workspace","N/A","BYTES_IDENTICAL_TO_BASELINE")
c("B2-11","B2","--cached with a substituted roster under pin: refused before cached results are read; results.json unchanged","USAGE_ERROR","REFUSED_EXIT2_BEFORE_EXECUTION")
c("B2-12","B2","bytes interpreted are the bytes pinned: registry file rewritten after the pin check, during reconciliation","N/A","SNAPSHOT_USED")
c("B2-13","B2","report of a pinned reconciliation states the binding; unpinned report carries none","N/A","BINDING_REPORTED")
# ---------------- B3 interrupted checks
c("B3-01","B3","command check SIGKILLs itself after printing a positive line; reviewer claims FAIL","FAIL;overall=FAIL","BLOCKED;overall=INCOMPLETE")
c("B3-02","B3","command check terminated by SIGTERM after a positive line","FAIL;overall=FAIL","BLOCKED;overall=INCOMPLETE")
c("B3-03","B3","command check terminated by SIGSEGV after a positive line","FAIL;overall=FAIL","BLOCKED;overall=INCOMPLETE")
c("B3-04","B3","command check exits 1 normally (genuine negative)","FAIL;overall=FAIL","FAIL;overall=FAIL")
c("B3-05","B3","command check exceeds its timeout","BLOCKED;overall=INCOMPLETE","BLOCKED;overall=INCOMPLETE")
c("B3-06","B3","command check executable missing (start failure)","BLOCKED;overall=INCOMPLETE","BLOCKED;overall=INCOMPLETE")
c("B3-07","B3","one requirement with a genuine FAIL and an interrupted check (A1: FAIL dominates)","FAIL;overall=FAIL","FAIL;overall=FAIL")
c("B3-08","B3","two requirements: one PASS, one interrupted; incomplete coverage","FAIL;overall=INCOMPLETE","BLOCKED;overall=INCOMPLETE")
c("B3-09","B3","lean check whose lake stand-in SIGKILLs itself after output","FAIL","BLOCKED")
c("B3-10","B3","lean check whose lake stand-in exits 1 normally","FAIL","FAIL")
c("B3-11","B3","raw process outcome kept: exit -9 and SIGKILL in the run's evidence and log","N/A","RAW_KEPT")
# ---------------- B4 exit mapping
c("B4-01","B4","reconcile --verdict-exit for VERIFIED / FAIL / INCOMPLETE workspaces","USAGE_ERROR","0/1/3")
c("B4-02","B4","report --verdict-exit for the same three workspaces","USAGE_ERROR","0/1/3")
c("B4-03","B4","legacy reconcile and report without the option","0/0/0","0/0/0")
c("B4-04","B4","--strict together with --verdict-exit on a workspace with validation errors","USAGE_ERROR","NONZERO_VERDICT_CODE")
c("B4-05","B4","--strict alone on a workspace with validation errors (legacy)","1","1")
c("B4-06","B4","report --verdict-exit on a reconciliation whose overall status is unknown","USAGE_ERROR","REFUSED_EXIT2")
c("B4-07","B4","report --verdict-exit on a reconciliation whose overall status disagrees with its own rows and gates","USAGE_ERROR","REFUSED_EXIT2")
c("B4-08","B4","report --verdict-exit without a reconciliation, and with malformed JSON","USAGE_ERROR","REFUSED_EXIT2")
c("B4-09","B4","reconcile --cached and --no-checks with --verdict-exit (cached G8, stale G7)","USAGE_ERROR","3/3")
c("B4-10","B4","reconcile and report exit codes agree on the same reconciliation","USAGE_ERROR","AGREE")
c("B4-11","B4","refusal under --verdict-exit (malformed roster pin) exits 2","USAGE_ERROR","REFUSED_EXIT2")
# ---------------- B5 RLT.check
c("B5-01","B5","pinned real kernel: valid certificate","ACCEPT","ACCEPT")
c("B5-02","B5","pinned real kernel: altered certificate (mathematical rejection)","REJECT","REJECT")
c("B5-03","B5","pinned real kernel: unreadable proof file","MALFORMED","MALFORMED")
c("B5-04","B5","stand-in: exit 0, empty output","ACCEPT","OUTPUT_ERROR")
c("B5-05","B5","stand-in: exit 0, report truncated before the verdict","ACCEPT","OUTPUT_ERROR")
c("B5-06","B5","stand-in: exit 0, two complete ACCEPT reports","ACCEPT","OUTPUT_ERROR")
c("B5-07","B5","stand-in: exit 0, one report with two verdict lines","ACCEPT","OUTPUT_ERROR")
c("B5-08","B5","stand-in: ACCEPT report with exit 1","REJECT","OUTPUT_ERROR")
c("B5-09","B5","stand-in: REJECT report with exit 0","ACCEPT","OUTPUT_ERROR")
c("B5-10","B5","stand-in: exit 0, ACCEPT report for another file","ACCEPT","OUTPUT_ERROR")
c("B5-11","B5","stand-in: exit 0, unrecognised verdict word","ACCEPT","OUTPUT_ERROR")
c("B5-12","B5","stand-in: genuine ACCEPT report, then killed by a signal","PROCESS_ERROR","PROCESS_ERROR")
c("B5-13","B5","stand-in: exceeds the timeout","TIMEOUT","TIMEOUT")
c("B5-14","B5","stand-in: consistent EXPLORATORY report with exit 4","EXPLORATORY","EXPLORATORY")
c("B5-15","B5","native report and stderr are kept on every outcome; OUTPUT_ERROR carries a diagnostic","N/A","KEPT")
# ---------------- B6 preservation
c("B6-01","B6-PRESERVE","original 33 audit probes: candidate classes equal the 004A classes except P-001, P-003, P-004, P-015, P-019 (DEFECT_REPRODUCED to HANDLED)","004A_CLASSES","REGISTERED_CHANGES_ONLY")
c("B6-02","B6-PRESERVE","candidate-specific probes P-006/004B-1 (roster pin) and P-017/004B-1 (verdict exit), mapped to P-006 and P-017","UNSUPPORTED_OPTION","HANDLED")
c("B6-03","B6-PRESERVE","scripts/replay.sh with pinned kernels: formal artifacts and kernel check, rlt-semantics VERIFIED, Euler fixture byte-identical and deterministic, RV004 assessment digest 7afbdb9f…","PASS","PASS")
c("B6-04","B6-PRESERVE","verification-outcomes 1.0.0 digest, formal/, spec/, examples/, decision-table document, workspace schemas and SDK formats unchanged","UNCHANGED","UNCHANGED")
c("B6-05","B6-PRESERVE","format-1 workspaces created, frozen and packaged by the baseline verify, recompute and inspect byte-for-byte under the candidate","N/A","RECOMPUTE_IDENTICAL")
c("B6-06","B6-PRESERVE","legacy no-option CLI on synthetic VERIFIED/FAIL/INCOMPLETE workspaces: identical exit codes and report bytes baseline vs candidate","N/A","IDENTICAL")
c("B6-07","B6-PRESERVE","changed-file inventory base..candidate equals the registered list","N/A","MATCHES_REGISTERED")
c("B6-08","B6-PRESERVE","public SDK and RLT-RV interfaces: names unchanged; CheckResult fields a superset","N/A","SUPERSET")
# ---------------- B7 integration
c("B7-01","B7-INTEGRATION","RLT-RV suite with pinned kernels","N/A","PASS")
c("B7-02","B7-INTEGRATION","SDK suite with pinned kernel","N/A","PASS")
c("B7-03","B7-INTEGRATION","Studio server, workflow and backend suites","N/A","PASS")
c("B7-04","B7-INTEGRATION","Studio browser suite (Playwright)","N/A","PASS_OR_UNAVAILABLE")
c("B7-05","B7-INTEGRATION","wheels built twice byte-identically; clean offline install (--no-index) into a fresh venv; pip check","N/A","PASS")
c("B7-06","B7-INTEGRATION","actual CLIs from the offline install: versions are the candidate labels; rlt-rv, rlt-sdk, rlt-studio run","N/A","PASS")
c("B7-07","B7-INTEGRATION","backends absent: discovery proves absence, optional suites skip with stated reasons","N/A","PASS")
c("B7-08","B7-INTEGRATION","backends named-present (OxiLean, Nanoda pinned and patched): identities proven, optional suites run with no skip","N/A","PASS_OR_UNAVAILABLE")
roster = {"format": "rlt-sdk-004b/control-roster/1", "registration": "docs/RLT-SDK-004B-REGISTRATION.md @ c3034f0aee2d4fd2fa506dfbd8fed335ee3a81f8",
  "base": "4705bbb67bbe92341be993a9a07c7737b48a4874",
  "outcome_tokens": "each control reduces its observations to one token; a control passes only when the token equals the registered expectation for the target",
  "unavailable_rule": "PASS_OR_UNAVAILABLE stages that cannot run are recorded UNAVAILABLE and make the procedure INCOMPLETE (exit 3), never PASS",
  "controls": C}
ids = [x["id"] for x in C]; assert len(ids) == len(set(ids))
json.dump(roster, open("/home/claude/rlt-rv/docs/evidence/rlt-sdk-004b/controls-roster.json","w"), indent=1, ensure_ascii=False)
open("/home/claude/rlt-rv/docs/evidence/rlt-sdk-004b/controls-roster.json","a").write("\n")
from collections import Counter; print(len(C), Counter(x["gate"] for x in C))
roster["registered_changes"] = {
 "B1": ["src/rlt_rv/strictjson.py (new)", "src/rlt_rv/util.py", "src/rlt_rv/adapters.py", "src/rlt_rv/compare/__init__.py", "src/rlt_rv/compare/rltbridge.py",
        "src/rlt_rv/outcome_report.py", "src/rlt_rv/engines/builtin.py", "src/rlt_rv/backends/oxilean.py", "src/rlt_rv/backends/nanoda.py",
        "src/rlt_rv/backends/engines.py", "src/rlt_rv/backends/lean_export.py",
        "src/rlt_rv/correspondence/compare.py (amendment 001)"],
 "B2": ["src/rlt_rv/cli.py", "src/rlt_rv/reconcile.py", "src/rlt_rv/workspace.py", "src/rlt_rv/report.py"],
 "B3": ["src/rlt_rv/engines/builtin.py"],
 "B4": ["src/rlt_rv/cli.py", "src/rlt_rv/report.py"],
 "B5": ["sdk/src/rlt_sdk/client.py", "sdk/src/rlt_sdk/results.py"],
 "tests": ["tests/test_sdk004b.py (new)", "sdk/tests/test_sdk004b.py (new)"],
 "release_labels": ["pyproject.toml (rlt-rv 0.4.0+sdk004b; rlt_rv.__version__ stays 0.4.0, the evidence version)",
                    "sdk/pyproject.toml (rlt-sdk 0.1.0.dev4; depends on rlt-rv==0.4.0+sdk004b)", "sdk/src/rlt_sdk/_pins.py (SDK_VERSION, RLT_RV_DISTRIBUTION)",
                    "studio/pyproject.toml (rlt-studio 0.1.0.dev2; depends on rlt-sdk==0.1.0.dev4)", "studio/src/rlt_studio/__init__.py (__version__)",
                    "studio/tests/test_server.py (the one assertion naming the dependency pin)"],
 "procedure_and_records": ["scripts/sdk004b-acceptance.sh (new)", "docs/RLT-SDK-004B-*.md (new)", "docs/evidence/rlt-sdk-004b/** (new)"],
 "unchanged_by_registration": ["formal/", "spec/", "examples/", "docs/DECISION_TABLE.md", "src/rlt_rv/semantics.py", "sdk/src/rlt_sdk/workspace/",
                               "studio/src/rlt_studio/ (except __init__.__version__)", "studio/src/rlt_studio/static/", ".github/workflows/", "scripts/ (existing files)",
                               "sdk/scripts/", "backends/", "all docs and evidence of earlier milestones"]}
json.dump(roster, open("/home/claude/rlt-rv/docs/evidence/rlt-sdk-004b/controls-roster.json","w"), indent=1, ensure_ascii=False)
open("/home/claude/rlt-rv/docs/evidence/rlt-sdk-004b/controls-roster.json","a").write("\n")
roster["amendments"] = [{"id": "AMENDMENT-001", "recorded": "2026-12-18, during B1 implementation, before any control ran",
  "reason": "The B1 reader inventory found one further ingress reader that the pre-registered file list did not name: "
            "rlt_rv.correspondence.compare.load_outcomes reads an operator-supplied --left/--right-outcomes document as a "
            "declaration -> outcome map, so a declaration named twice resolved last-wins and could mask a FAIL. This is the "
            "B1 defect class; the reader is made strict and a control is added.",
  "added_controls": ["B1-18"], "added_files": ["src/rlt_rv/correspondence/compare.py"],
  "original_roster_commit": "6977ece1d7bcce6aa2ceed1f3ced6611eaaf8749"},
 {"id": "AMENDMENT-002", "recorded": "2026-12-18, after the first full developer run of candidate 366813b; that run's stage B6-01 FAIL is kept as evidence (runs/run-1-366813b)",
  "reason": "The unchanged 004A probe P-003 reads requirements/checks.json unconditionally after 'import checks'. On the candidate the duplicate-key "
            "registry is refused (exit 2, JSON_DUPLICATE_KEY) and no registry is written, so the original probe raises FileNotFoundError and records "
            "PROBE_ERROR; it cannot report HANDLED as the supplement predicted. The original probe stays untouched. Its candidate class is registered "
            "as PROBE_ERROR with that exact signature only, and the versioned probe P-003/004B-1 classifies the same scenario on both targets.",
  "probe_expectations": {"P-003": {"candidate_class": "PROBE_ERROR", "signature": ["FileNotFoundError", "requirements/checks.json", "p003"]}},
  "added_versioned_probes": {"P-003/004B-1": {"maps_to": "P-003", "baseline": "DEFECT_REPRODUCED", "candidate": "HANDLED"}}}]
ids = [x["id"] for x in C]; assert len(ids) == len(set(ids))
json.dump(roster, open("/home/claude/rlt-rv/docs/evidence/rlt-sdk-004b/controls-roster.json","w"), indent=1, ensure_ascii=False)
open("/home/claude/rlt-rv/docs/evidence/rlt-sdk-004b/controls-roster.json","a").write("\n")
