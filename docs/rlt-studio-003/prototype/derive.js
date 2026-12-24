// The page's own copy of the correspondence rules (SEMANTICS.md). Control PR07 compares it with record_check.py.
const AUTHORS = ["claim-author", "formalization-author"], ORDER = ["FAITHFUL", "FAITHFUL_IN_PART", "UNFAITHFUL"];
function reviewWord(relations, contextAgrees = true) {
  if (relations.includes("DIFFERENT") || !contextAgrees || relations.every((r) => r === "UNMAPPED")) return "UNFAITHFUL";
  return relations.some((r) => r === "FORMAL_WEAKER" || r === "UNMAPPED") ? "FAITHFUL_IN_PART" : "FAITHFUL";
}
function combinedWord(active) {
  const words = [...new Set(active.filter((r) => r.independent === true).map((r) => r.result))];
  if (words.length === 0) return "UNREVIEWED";
  if (words.length > 1) return "DISPUTED";
  return active.some((r) => AUTHORS.includes(r.role) && ORDER.indexOf(r.result) > ORDER.indexOf(words[0])) ? "DISPUTED" : words[0];
}
