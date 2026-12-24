# RLT Studio 003, addendum 003A: readings confirmed, two safeguards

Registered 2026-12-24, **before any reader or schema is modified**. State: **PROVISIONAL**. It applies where it differs from [AMENDMENT-003.md](../amendment-003/AMENDMENT-003.md), which stays as registered at `c722ae2a69c217907cfb0c10d5da9c83f5f74379`.

## Dan's decision

**Q1 to Q6 of amendment 003 are confirmed,** with two safeguards:

1. Administrative corrections preserve original timestamps, identifiers, chronology and evidence bindings.
2. A late reply does not automatically reopen a dispute. New material evidence, or a substantive objection, has a documented route to reopening.

Sections A and B say what these mean exactly. **Points marked † are the developer's proposals and await Dan's confirmation.**

## A. Administrative corrections

**A1. The original stays, byte for byte.** A correction is a new entry that names the original by digest. The original's `id`, `date` and digest remain the effective ones, for the order of events, every time limit and every binding. Both entries are shown, the original first.

**A2. Two fields can be corrected this way:** `reviewer.name` and `independence.recorded_by`. This narrows Q3. The `id`, `date` and `supersedes` of the correction describe the correction itself, and replace nothing.

**A3. A wrong `id` or `date` in an original is no administrative matter.** It is corrected by a new substantive review, which reopens the dispute. The original stays with its error visible.

**A4. Chronology.** A correction is dated on or after the entry that it corrects, `CHRONOLOGY` otherwise. A later record keeps the order of the earlier reviews and adds new ones after them, `HISTORY_LOST` otherwise.

**A5. Evidence bindings.** The correction keeps the claim digest, source version, statement digest and version, and evidence references. An evidence item that a review, answer, finding or adjudication names keeps its id, artifact digest and size in every later record, `EVIDENCE_BINDING` otherwise. Changed evidence is a new item with a new id.

**A6. Corrections in a row** all lead back to the first original. An adjudication bound to it stays bound to it.

**A7. Answers, replies, invitations, findings and adjudications** are corrected by a further entry. An altered one is `HISTORY_LOST`, as before.

## B. The route to reopening

**B1. A late reply** is recorded and shown, and the adjudication holds. Beside it the record shows this route, and says that the content of the reply is undecided. The person who keeps the record informs the objector of the route, documented like an invitation †.

**B2. Two ways in:**

| Way | What is filed |
|---|---|
| **Substantive objection** | an author's review that states a material discrepancy, as in Q2 |
| **New material evidence** | a reopening request |

**B3. A reopening request** names the adjudication, who files it and in what role, the date, each piece of evidence by SHA-256 and size, the part or context entry it bears on, what it shows, and why that is material.

**B4. Effect.**

| Request | Result |
|---|---|
| complete, from an author or a counted independent reviewer of the statement † | **reopened at once**, `LAPSED` |
| incomplete | listed as `REQUEST_INCOMPLETE`, with what is missing. The adjudication holds, and the request can be completed |
| complete, from anybody else † | listed as `AWAITING_ADOPTION`. It reopens when an author or a counted reviewer adopts it by name |
| every piece of evidence was already named in the adjudicated state | listed as `ALREADY_CONSIDERED`, and the adjudication holds † |

Completeness is checked by the reader, and materiality is judged by people, as with objections in amendment 001. A complete but mistaken request therefore reopens until it is decided.

**B5. After reopening** the verdict follows from the reviews, so it reads `DISPUTED` while the objection stands. A request never raises a verdict. A new adjudication needs a new documented invitation, Q5, and one finding for each request, `FINDING_INCOMPLETE` otherwise.

**B6. Requests only accumulate.** A later record that leaves one out is `HISTORY_LOST`.

## Place and effect

All of this belongs to Studio 004. Studio 003 reads no adjudication, and an objection there gives `DISPUTED` directly. Requests need a new list in `research-record`; `claim` and `correspondence` keep their bytes. No format changes now, and no digest is frozen.

## Controls

[controls.json](controls.json) registers 23 controls, SG01 to SG23, with literal expected results: 19 negative, four positive, nine mandatory. The 36 controls of amendment 003 stay as registered. AP27 and AP28 still hold, since the fields that differ there are the correction's own.
