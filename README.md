# Practitioner credentialing

This repository implements the Challenge E three-stage credentialing workflow as a deterministic Python engine.

## Run

```bash
python3 -m credentialing.engine --run
python3 -m pytest -q
```

The engine emits `snapshots/snapshot-01.json`, `snapshot-02.json`, and `snapshot-03.json` for chronological export dates 2026-11-01, 2026-11-15, and 2026-11-29. Each snapshot conforms to `credentialing-snapshot/1` and links to its predecessor using the predecessor file's SHA-256. Re-running produces the same content and hashes.

## Evidence status

The assignment, procedure, and original stakeholder interview are present. The required attester table, privilege criteria, authority roster, and three office-export batches are absent from this checkout. The implementation therefore produces a truthful partial result. It does not invent practitioner identities, attestations, primary-source verifications, eligibility decisions, approvals, or clinical privileges. Each snapshot uses the schema-required `UNAVAILABLE_SOURCE_EXPORTS` sentinel application to make the missing dependency state explicit. See [outputs/source-manifest.md](outputs/source-manifest.md).

## Outputs

- `outputs/practitioner-register.md` preserves the applicant-record boundary.
- `outputs/verification-report.md` records verification results and the absence of admissible source responses.
- `outputs/privilege-decisions.md` records that no decision or privilege determination is admitted.
- `outputs/source-manifest.md` enumerates available and missing dependencies.
- `outputs/rules.md` records the applied procedure rules.
- `outputs/run-log.md` records the execution.
- `SKILL.md` documents the reusable skill entry point.

The supplied interview and source PDFs remain byte-for-byte unchanged.
