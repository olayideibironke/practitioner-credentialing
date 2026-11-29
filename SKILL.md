# Practitioner credentialing skill

Run `python3 -m credentialing.engine --run` from the repository root. The engine reads `source-inputs/office-exports/batch-01`, `batch-02`, and `batch-03` when supplied, writes sealed JSON snapshots under `snapshots/`, and refreshes the required reports under `outputs/`.

The processor preserves the distinction between applicant records, authoritative attestations, verification results, practitioner decisions, and privilege determinations. It never promotes missing evidence to a positive result. Snapshot predecessor links contain the prior snapshot path and SHA-256.
