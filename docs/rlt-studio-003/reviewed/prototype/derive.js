// The page's own copy of the correspondence rules. Control PR07 compares it with record_check.py.
const COUNTED = ["claim-author", "independent"];
function reviewWord(relations, contextAgrees = true) {
  if (relations.includes("DIFFERENT") || !contextAgrees || relations.every((r) => r === "UNMAPPED")) return "UNFAITHFUL";
  return relations.some((r) => r === "FORMAL_WEAKER" || r === "UNMAPPED") ? "FAITHFUL_IN_PART" : "FAITHFUL";
}
function combinedWord(reviews) {
  const words = [...new Set(reviews.filter((r) => COUNTED.includes(r.relation)).map((r) => r.result))];
  return words.length === 0 ? "UNREVIEWED" : words.length === 1 ? words[0] : "DISPUTED";
}
