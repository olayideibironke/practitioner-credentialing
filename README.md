# Challenge E — Practitioner Credentialing

**Status: source-gated workflow rebuilt, tested and published; real office exports still unavailable.**

This is the learner's original Challenge E repository. The Work Sim interview
(`interviews/project-e-practitioner-credentialing-20261126-1710.md`) and starter
`snapshot.schema.json` are unchanged. The hospital, patient-care privileges and
practitioner decisions described here belong to the training scenario. The
automation does not exercise clinical judgment or issue actual appointments.

## Evidence found

The following source is accessible and was read directly through the connected
Google Drive account:

- [Larkhollow initial appointment procedure — LARK-MSO-2026.1](https://docs.google.com/document/d/1v442U759TGLwnElS24xF1MmvovZjBSHy4KKe2Nl-GDk/edit)
  (effective January 1, 2026).
- The existing local copies `source-inputs/LARK-MSO-2026.1.pdf`
  and `source-inputs/challenge-e-assignment.pdf` remain unchanged.
- The learner's original Work Sim stakeholder interview is preserved.

The following **original training-case dependencies have not been located** in
the accessible connected Drive search or repository:

1. `attester-table.md` — accepted original/designated-equivalent verification sources;
2. `privilege-criteria.md` — the currently authorized privilege groups,
   certifying boards and required training;
3. `authority-roster.md` — Governing Body and medical staff signatory powers
   at each decision date;
4. The three original Medical Staff Office record/document export batches
   for **November 1, November 15 and November 29, 2026**.

The source manifest in `outputs/source-manifest.md` records these limitations.
**No practitioner identities, primary-source verification results, clinical
dispositions, committee approvals or active privileges are fabricated.**
Each missing-caseload snapshot uses the contract-required
`UNAVAILABLE_SOURCE_EXPORTS` sentinel, explicitly not a person.

## What was rebuilt

`credentialing/workflow.py` is an event-driven, deterministic engine
separating applicant statements, primary-source verifications, dispositions,
Governing Body decisions and active privilege groups. It models:

- §1: nine-item completeness check, signed Authorization and Release gate,
  written missing-item request and 30-calendar-day deadline, including day 30.
- §2 / §11: immutable revisions, entry-specific discrepancies, re-opening
  affected evidence rather than erasing entire history.
- §3: licensure, experience, gaps, education, certification and references,
  with accepted-source checks and blocking of applicant-mediated responses.
- §3 / §8: two independent, signed and current peer references; disqualification
  of family members, wrong-discipline peers and stale direct work; overdue
  reminder after day 64.
- §8: current-revision packet readiness only when all six elements are
  resolved or properly disposed, all nine intake items are complete and a
  separate packet occurrence precedes the committee decision.
- §9: signatory powers, body/outcome restrictions, invalid/superseded revision
  decisions, and prevention of duplicate Governing Body approvals.
- §10: **only** roster-verified Governing Body approval can activate its
  specifically named requested/published privilege groups, on its recorded
  effective date, with a one-year initial cycle and monitored conditions.

The current implementation does not pretend to support all detailed
credentialing exceptions without the actual office source tables. All
source-dependent decisions **fail closed**.

## Reproduce and validate

Use Python 3.12 from the repository root:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m credentialing.engine --run
python -m credentialing.engine --validate
```

GitHub Actions automatically runs the same tests and publishes validated
snapshots and public, non-private markdown reports to `main`.

The tests in `tests/test_workflow.py` use **isolated invented identifiers
starting DEMO-** to establish how the implementation behaves. These scenarios
are **not** Larkhollow file evidence and do not appear as practitioner outcomes
in the official snapshots.

## What the original exports must supply

The runner looks in `source-inputs/office-exports/batch-01/`,
`batch-02/` and `batch-03/`. Each batch can hold a normalized JSON
wrapper such as `records.json` with:

```json
{
  "batch": 1,
  "events": [
    {
      "source_id": "ORIGINAL-EXPORT-IDENTIFIER",
      "locator": "Actual original file, tab and row or page",
      "event_id": "ACTUAL-OFFICE-EVENT-ID",
      "type": "application",
      "application_id": "ACTUAL-OFFICE-APPLICATION-ID",
      "revision": 1,
      "received_at": "YYYY-MM-DD",
      "completeness": {}
    }
  ]
}
```

This is a **structural illustration**, not a sample practitioner or claim that
any record was obtained. Only map real rows after retrieving the original
authorized documents. The governing tables have analogous source-preserving
JSON adapters under `source-inputs/`, with `source_type` matching
`attester-table`, `privilege-criteria` or `authority-roster`, and
nonempty `data`. No adapter may silently invent or generalize authority.

Private medical staff records and primary-source correspondence should not
be pushed to a public repository. Review the actual source's confidentiality
and sharing requirements first, then use an authorized, redacted workflow.

## Output files

- `snapshots/snapshot-01.json` — as of 2026-11-01
- `snapshots/snapshot-02.json` — as of 2026-11-15
- `snapshots/snapshot-03.json` — as of 2026-11-29
- `outputs/practitioner-register.md` — evidence-backed current case states
- `outputs/verification-report.md` — six-element verification review
- `outputs/privilege-decisions.md` — admission, decisions and activation
- `outputs/source-manifest.md` — evidence provenance and missing sources
- `outputs/rules.md` — source-section-specific procedure rules
- `outputs/run-log.md` — three-stage audit overview

**Assessment boundary:** Green CI proves the engine, synthetic regression
tests and schema checks passed. It does not mean genuine practitioner
files have been reviewed, any real appointment was approved, or Tacitt has
reassessed Challenge E (previously **7/100**). This repository is **not yet
ready for resubmission as a complete source-backed assignment** until the
original office export case materials are obtained.
