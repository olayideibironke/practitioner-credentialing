# Applied rules: LARK-MSO-2026.1

Primary source: Initial appointment — Medical Staff Office procedure, approved
by Larkhollow Executive Committee, effective 2026-01-01. Original:
https://docs.google.com/document/d/1v442U759TGLwnElS24xF1MmvovZjBSHy4KKe2Nl-GDk/edit

- §1 Intake: nine explicit completeness criteria, signed Larkhollow Authorization
  and Release before any verification query, 30 calendar days after documented
  written request (day 30 counts), preserve every application revision.
- §2 Reconciliation: CV/application/source discrepancies recorded verbatim;
  applicant must resolve them. Changing entry details reopens affected check
  without deleting prior verifications or blocking unrelated work.
- §3 Six checks: licensure, experience, 30-day gaps, education/training, board
  certifications and peer references; silent and applicant-routed replies fail.
  Accepted original / designated equivalent sources require attester-table.md.
  An actually closed institution can justify documented secondary route.
- §3 Licensure: current, active, full, unrestricted Washington licence, while
  every declared other active/inactive licence is verified. Restrictions are
  findings requiring Clinical Director disposition, not staff judgments.
- §3 Gaps: compute inclusive coverage across history since professional school;
  missing explanations for gaps >=30 days return incomplete; gaps >=180 days
  require Clinical Director disposition even if explained.
- §3 References: two qualifying same-discipline non-family professional peers,
  direct work within prior two years, signatures current to presentation;
  up to three attempts 21 days apart; 64+ days triggers new-referee request.
- §3 Privileges: exact published privilege group, certifying board and training
  criteria must come from privilege-criteria.md. Unsupported subset is a
  finding; no supporting certification is eligibility question.
- §8 Packet readiness: six checks resolved, allowed dispositions for findings,
  no open discrepancy, verification usable since revision-one receipt, packet
  bound to the current application revision.
- §9 Committee: roster verifies signatory/date/body; recommendations cannot
  approve. Only admitted Governing Body decision against previously presentable
  same revision activates privileges. Superseding decisions must cite previous.
- §10 Activation: start at effective date (or decision date), one-year cycle,
  approved exact groups only, conditions tracked by name/due date.
- §11 Re-entry: new revisions, new evidence, expirations, refused decisions,
  withdrawals and Clinical Director discontinuation remain separate history.

The schema contract at snapshot.schema.json is unchanged. This implementation
is fail-closed: it refuses to infer accepted sources, board criteria, committee
authority or verified practitioner evidence when supporting records are absent.
No actual outreach, medical judgment or clinical activation occurs.
