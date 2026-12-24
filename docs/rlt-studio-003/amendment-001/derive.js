// Correspondence rules with amendment 001, for a later page. Controls PR07 and AM35 compare it with record_check.py.
const AUTHORS = ["claim-author", "formalization-author"], ORDER = ["FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL"];
function reviewWord(relations, contextAgrees = true) {
  if (relations.includes("DIFFERENT") || !contextAgrees || relations.every((r) => r === "UNMAPPED")) return "UNFAITHFUL";
  return relations.some((r) => r !== "SAME") ? "FAITHFUL_IN_PART" : "FAITHFUL";
}
function combinedWord(active) {
  const words = [...new Set(active.filter((r) => r.independent === true).map((r) => r.result))];
  if (words.length === 0) return "UNREVIEWED";
  if (words.length > 1) return "DISPUTED";
  return active.some((r) => AUTHORS.includes(r.role) && ORDER.indexOf(r.result) > ORDER.indexOf(words[0]) && (r.discrepancies || []).length > 0) ? "DISPUTED" : words[0];
}
function relation(c) {
  if (c === null) return "UNMAPPED";
  const v = [c.conclusion, c.assumptions, c.scope], has = (w) => v.some((x) => w.includes(x));
  if (has(["DIFFERENT", "CHANGED", "SHIFTED"])) return "DIFFERENT";
  const less = has(["WEAKER", "ADDED", "NARROWER"]), more = has(["STRONGER", "FEWER", "WIDER"]);
  return less && more ? "MIXED" : less ? "FORMAL_WEAKER" : more ? "FORMAL_STRONGER" : "SAME";
}
