---
name: practitioner-credentialing
description: Evidence-gated initial appointment credentialing for Larkhollow Community Hospital under LARK-MSO-2026.1, with separate application revisions, primary-source verifications, committee decisions, and effective privilege activation.
---

# Practitioner Credentialing — LARK-MSO-2026.1

This Agent Skill processes only a hospital's *initial appointment* training
case. It never creates missing practitioners, approves credentials, selects
clinical privileges, issues primary-source queries, sends applicant letters,
or activates privileges in a production hospital system.

## Source acquisition

Use the original learner-conducted and unchanged interview under `interviews/`.
Consult the [versioned official Larkhollow procedure](https://docs.google.com/document/d/1v442U759TGLwnElS24xF1MmvovZjBSHy4KKe2Nl-GDk/edit),
the assignment and procedure PDF copies, the closed
`attester-table.md` accepted-source list, the versioned privilege criteria,
the date-effective authority roster, and each **original** office export
batch of November 1, November 15 and November 29, 2026. Their missing
availability is recorded in `outputs/source-manifest.md`.

Do not confuse an original Google Doc/PDF, a normalized secondary JSON
export, and a human verification response. Source identity, date,
method, recipient, file revision, and page/row locator must be retained.
Never reproduce confidential professional or personnel information in a
public repository.

## Chronological replay

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m credentialing.engine --run
python -m credentialing.engine --validate
```

The engine writes three cumulative, immutable-by-history
`credentialing-snapshot/1` schema outputs and links consecutive snapshots
by SHA-256. The snapshot clock is the original batch's export date, never
the computer execution date. Keep the original interview and schema
unchanged.

## Evidence and review controls

1. Enforce all nine signed/completed intake requirements. A missing signed
   Larkhollow release blocks all primary-source requests. Start the 30-day
   intake deadline only from an *observed written letter date*.
2. Check all six elements (licensure, experience, 30-day gaps, education and
   training, certification, peer references). The actual accepted-source table
   determines original/designated equivalent source admissibility.
   Applicant-routed documents never satisfy primary-source verification.
3. Maintain the permanent source attempt history, discrepancies and any
   source-named changed fields across application revisions. An unexplained
   gap returns incomplete; a gap of 180+ days requires Clinical Director
   consideration whether or not explained.
4. For peer references require two current, direct, same-discipline,
   non-related and properly signed attestations. Three outreach attempts
   21 days apart and 64-day overdue escalation must preserve original
   attempts; non-response is not acceptance.
5. Prepare packets only from current-revision, usable verifications. Keep
   Clinical Director findings and dispositions separate. A committee packet
   must be a separately recorded fact, not a staff assumption.
6. Evaluate each committee decision against the authority roster on its
   actual date and the packet revision. A Credentials or Executive Committee
   recommendation never approves. A later Governing Body decision may
   supersede a prior decision only with a valid reference.
7. Activate only the exact published/requested privilege groups explicitly
   granted by an *admitted Governing Body decision*. Honor its effective
   date, one-year cycle, named conditions and due dates.
8. A later revision, new evidence, changed source, expiry, inadmissible
   decision, withdrawal, or Clinical Director discontinuation creates a
   new history occurrence; it does not erase earlier evidence.

## Blocked sources and scope

The original attester table, criteria, roster and office export batches have
not yet been located through the connected Drive account. The official
published snapshots therefore contain only the clearly labelled
`UNAVAILABLE_SOURCE_EXPORTS` sentinel until **actual original case
records** are admitted.

Synthetic tests demonstrate code behavior but are never used to make real
practitioner outcomes. Passing CI does not mean the case has been completed,
that any external regulator has approved it, or that a Tacitt score changed.

The processor implements a source-gated foundation, not a substitute for the
full source-dependent business workflow. The Medical Services Professional,
Clinical Director, Medical Staff leadership and Governing Body retain all
their actual roles and approvals.
