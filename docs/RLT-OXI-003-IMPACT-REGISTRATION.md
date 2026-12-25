# RLT-OXI-003: historical impact assessment of G3, G7, I1 and I2

2026-12-24, by Dan's decision 7. **REGISTERED before any record was classified.** The assessment only reads. It changes no evidence, acceptance or verdict.

## Question

Which recorded successes rest on one of the four defects? **"Affected" says that the record cannot carry its success by itself. It leaves open whether the result is wrong.**

## Classes

Each pair of record and defect gets one class.

| Class | Condition, all from stored bytes |
|---|---|
| **CONFIRMED AFFECTED** | the record states a success, and the bytes show that the missing condition was missing |
| **CONFIRMED UNAFFECTED** | the bytes show that the condition was met, or that the record states no success by this route |
| **UNASSESSED** | everything else: unopened, unavailable, or not decidable from the bytes. **This is the default** |

A summary, a memory, a digest reported by an operator or a later replay moves nothing out of UNASSESSED.

| Defect | Affected when a success is recorded and … | Unaffected when … |
|---|---|---|
| **G7** | a `lean-backend-report/1` stands without its original request, or the request names another export than the obligation | the same record holds the original request, its canonical digest equals `request_sha256`, and its export digest is the registered one; or the report states no pass |
| **G3** | the engine list marks the build unidentified, or gives no identity | the record holds a matching build record and the measured digest; or states no success from that engine |
| **I1** | exit 0 of `--verdict-exit` is recorded | the record comes from a tool without this option |
| **I2** | part A gave `ACCEPTED` in scope `kernel` | the record comes from another tool, or states another status |

A record made as a fixture, stand-in or negative control is counted apart and labelled so.

## Coverage

1. **First pass, here:** JSON files and packed archives on the published branches of `rlt-rv`. The branches of the 006 series and of RLT-SDK-013 are left unread because of the blind challenges, and count as UNASSESSED.
2. **Later, each on Dan's word:** `rlt` and `oxilean`; research repositories that used the adapter or a comparison, such as Kalman filter, InfinityTwo, LeanQEC, Velvet, Refuto, Fractal Neural Synthesis and Doppio; archives held only on the server, in Backblaze or on DAN51SSD. All UNASSESSED until then.

## Consequence

An affected report is disqualified under [amendment 001](RLT-OXI-003-AMENDMENT-001.md). An acceptance that cites one keeps its text and gets a note beside it, after Dan has seen the list. Whether a fresh replay is needed is decided case by case.

## Controls of the assessment

| Id | Expected |
|---|---|
| HA01 | a valid report without its request, stating a pass → affected by G7 |
| HA02 | the same with its original request and the right export → unaffected |
| HA03 | a request with another export, or with a digest that differs → affected |
| HA04 | a rejected proof → unaffected by G7 |
| HA05 | a comparison marked unidentified, success stated → affected by G3 |
| HA06 | an unreadable or unknown file → unassessed |
| HA07 | every count adds up to the files read, and unread parts are named |
