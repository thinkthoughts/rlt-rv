"""Writes the five draft schemas. Prototype only; formats carry the suffix 1-draft until Dan approves them."""
import json, pathlib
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
    id=ID, text=T, amends_sha256=NSHA,
    source=o(kind=e("own", "publication", "repository", "conversation"), attribution=T, citation=T, locator=T, sha256=NSHA, wording=e("verbatim", "paraphrase"), may_publish={"type": "boolean"}),
    parts=a(o(id=ID, text=T, kind=e("mathematical", "computational", "physical"), bound=e("none", "lower", "upper", "exact", "interval")), 1),
    conventions=a(o(id=ID, text=T, basis=T)), definitions=a(o(id=ID, term=T, meaning=T)),
    assumptions=a(o(id=ID, kind=e("hypothesis", "axiom-set", "model", "scope"), text=T)),
    statements=a(o(id=ID, system=e("rlt", "lean"), name=N, text=T, identity={"anyOf": [{"type": "null"}, o(scheme=e("rlt-statement-sha256", "rlt-rv-strict-digest", "source-file-sha256"), value=SHA)]},
                   parts=a(ID, 1), assumptions=a(ID), obligation={"anyOf": [{"type": "null"}, ID]})))),
 "correspondence": ("One person's reading of one formal statement against the written claim. It can neither raise nor lower a kernel verdict.", o(
    id=ID, claim_sha256=SHA, statement=ID, statement_text_sha256=SHA, date=DATE,
    reviewer=o(name=T, relation=e("formalization-author", "claim-author", "independent")),
    items=a(o(part=ID, relation=e("SAME", "FORMAL_STRONGER", "FORMAL_WEAKER", "DIFFERENT", "UNMAPPED"), note=T), 1),
    context=a(o(ref=ID, agrees={"type": "boolean"}, note=T)), result=e("FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL"), basis=T)),
 "evidence": ("Imported results, in the words of the tool that gave them. Imported means: this Studio did not run it.", o(
    claim_sha256=SHA, items=a(o(id=ID, lane=e("proof", "execution", "observation"), statement={"anyOf": [{"type": "null"}, ID]}, parts=a(ID, 1), text=T, native=o(tool=T, status=T),
      strength=e("KERNEL_CHECKED", "CERTIFICATE_CHECKED", "REVIEWED_ARGUMENT", "REPORTED_BY_SOURCE", None), trusts=a(T), run_by=e("claim-author", "developer", "independent"), possession=POSSESSION,
      repository=T, commit={"type": ["string", "null"], "pattern": "^[0-9a-f]{40}$"}, artifact={"anyOf": [{"type": "null"}, o(sha256=SHA, bytes={"type": ["integer", "null"], "minimum": 0}, locator=T)]}, date=DATE,
      observation={"anyOf": [{"type": "null"}, o(instrument=e("device", "simulator", "model"), device=N, date={"anyOf": [{"type": "null"}, DATE]}, raw_data_sha256=NSHA, analysis=N, uncertainty=N)]})))),
 "requirements": ("What is still open, and which gate it waits for.", o(
    claim_sha256=SHA, items=a(o(id=ID, text=T, state=e("OPEN", "MET", "OUT_OF_SCOPE"), basis=N, waits_for=N)))),
 "research-record": ("The portable record: a list of files by digest, replays and decisions. It has no overall verdict.", o(
    id=ID, title=T, claim=FILE, evidence=FILE, requirements=FILE, reviews=a(FILE), package={"anyOf": [{"type": "null"}, o(path=FILE["properties"]["path"], sha256=SHA, freeze_manifest_sha256=SHA, claim_path=T)]},
    replays=a(o(by=T, relation=e("developer", "independent"), result=e("REPRODUCED", "DIFFERS", "INCOMPLETE"), possession=POSSESSION, native=T, date=DATE, scope=T, reference=T, differences=a(T))),
    acceptance=a(o(decision=e("ACCEPTED", "PARTIAL", "DECLINED"), by=T, date=DATE, scope=T, reference=T)))),
}
for k, (d, s) in S.items():
    f = f"rlt-studio/{k}/1-draft"; s["properties"] = {"format": {"const": f}, **s["properties"]}; s["required"] = ["format", *s["required"]]
    (HERE / f"{k}-1.schema.json").write_text(json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema", "$id": f"urn:rlt-studio:{k}:1-draft", "title": f, "description": d, **s}, indent=1) + "\n")
