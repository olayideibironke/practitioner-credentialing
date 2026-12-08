# Challenge E — Verification and source limits

**Result: BLOCKED for original-case verification.** No original office export batch, attester table, privilege criteria or authority roster could be inspected. No actual practitioner count, verification result, committee decision, packet readiness or activation can be independently checked.

## Independently recomputed check (synthetic tests only)

The inclusive gap between 2025-04-02 and 2025-11-30 contains 243 calendar days: April 2–30 (29) + May (31) + June (30) + July (31) + August (31) + September (30) + October (31) + November (30) = 243 days. This is greater than the 180-day Clinical Director threshold described in LARK-MSO-2026.1 §3. This arithmetic was recomputed from calendar month lengths, independently of the Skill's gap-merging function. The scenario is **fictional test input**, not an office file.

## Checks on available evidence

- The original procedure is accessible at https://docs.google.com/document/d/1v442U759TGLwnElS24xF1MmvovZjBSHy4KKe2Nl-GDk/edit
- The unchanged snapshot.schema.json is checked by the Python JSON Schema validator and a predecessor SHA-256 chain check.
- Synthetic regression tests cover intake, evidence gating, career gaps, reference eligibility and Governing Body activation.
- The supplied three training-case exports and governing tables remain missing; no assessor-facing source-backed snapshot is declared sealed or supported.

## Pending required verification

On obtaining the three actual exports, process each against the original source records; recompute at least one **real case quantity** independently of the Skill and document application ID, original page/row, governing rule, expected versus actual result and any correction.
