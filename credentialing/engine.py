#!/usr/bin/env python3
"""Three chronological credentialing snapshots with evidence-linked actions.

Actual office exports are required to make practitioner-specific findings.
No institutional record or human committee authority is synthesized.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from collections import Counter

from .workflow import CaseLedger, ELEMENTS, COMPLETENESS, action

ROOT = Path(__file__).resolve().parent.parent
MISSING_ID = "UNAVAILABLE_SOURCE_EXPORTS"
DATES = ("2026-11-01", "2026-11-15", "2026-11-29")
NAMES = ("attester-table.json", "privilege-criteria.json", "authority-roster.json")

def sha256(path:Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path, content):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(content, encoding="utf-8")

def jsonwrite(path,obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n")

def load_governance(root):
    deps, values = {}, []
    for fname in NAMES:
        path = root / "source-inputs" / fname
        if path.is_file():
            try:
                item = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(item,dict) or item.get("source_type") != fname[:-5] or not item.get("data"):
                    raise ValueError("Invalid source label or empty governing data")
                values.append(item["data"])
                deps[fname]={"status":"provided-and-parsed","sha256":sha256(path)}
            except (OSError, ValueError, TypeError):
                values.append(None)
                deps[fname]={"status":"invalid","sha256":sha256(path)}
        else:
            values.append(None)
            deps[fname]={"status":"unavailable"}
    return deps, values

def load_batch(folder):
    records, docs, parsed, errors = [],[],[],[]
    if not folder.exists():
        return [folder.name + "/(source batch unavailable)"], [], [], ["Source export folder unavailable"]
    for path in sorted(x for x in folder.rglob("*") if x.is_file()):
        relative=path.relative_to(folder).as_posix()
        if path.suffix.lower() != ".json":
            docs.append(relative)
            continue
        records.append(relative)
        try:
            body=json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(body,dict) or body.get("batch") != int(folder.name[-2:]) or not isinstance(body.get("events"),list):
                raise ValueError("Source batch/records wrapper invalid")
            for row in body["events"]:
                if not isinstance(row,dict) or not row.get("source_id") or not row.get("locator"):
                    errors.append("Missing original source ID/locator in "+relative)
                    continue
                parsed.append(row)
        except (ValueError,OSError,TypeError) as exc:
            errors.append("Unreadable normalized evidence "+relative+": "+type(exc).__name__)
    if not records:
        records=[folder.name + "/(record exports unavailable)"]
    return records,docs,parsed,errors

def sentinel(message="Required applicant exports and governing tables are unavailable"):
    return {
        "application_id": MISSING_ID, "revision":1,"status":"intake-incomplete",
        "elements":{k:"outstanding" for k in ELEMENTS}, "packet_presentable":False,
        "decisions":[], "approval_decision_id":None,"activation":None,
        "monitored_conditions":[],
        "action_queue":[action(message, "Medical Staff Office")]
    }

def build_snapshot(batch, as_of, predecessor, records, docs, produced, applications):
    return {
        "schema_version":"credentialing-snapshot/1",
        "snapshot_id":f"snapshot-{batch:02d}-{as_of}",
        "predecessor":predecessor,
        "batch":batch,"as_of":as_of,
        "consumed":{"record_files":records,"documents":docs},
        "produced":produced,
        "rules_file":"outputs/rules.md",
        "applications":applications or [sentinel()]
    }

def validate(snapshot, schema=None):
    if schema is not None:
        import jsonschema
        jsonschema.Draft202012Validator(schema,format_checker=jsonschema.FormatChecker()).validate(snapshot)
    else:
        assert snapshot["schema_version"]=="credentialing-snapshot/1"
        assert snapshot["applications"]
        assert snapshot["batch"] in (1,2,3)
        assert all(set(x["elements"])==set(ELEMENTS) for x in snapshot["applications"])
    return True

def report_outputs(root, snapshots, provenance, dependencies, errors):
    folder=root/"outputs"
    folder.mkdir(exist_ok=True)
    deliverables=root/"deliverables"
    deliverables.mkdir(exist_ok=True)
    final=snapshots[-1]["applications"]
    real=[x for x in final if x["application_id"] != MISSING_ID]
    manifest=[
        "# Credentialing source and provenance manifest",
        "",
        "Original Work Sim interview and starter schema were preserved.",
        "The source Google Doc for procedure LARK-MSO-2026.1 was read via connected Google Drive.",
        "The supplied local procedure and challenge assignment PDFs remain unchanged.",
        "",
        "| Governing dependency | Source status |",
        "|---|---|",
    ]
    manifest.extend(f"| `{name}` | {data['status']} |" for name,data in dependencies.items())
    manifest.extend(["", "| Office batch | Export date | File references | Applications in snapshot |",
                     "|---|---|---|---:|"])
    for item in snapshots:
        manifest.append(f"| {item['batch']} | {item['as_of']} | " +
                        ", ".join(item["consumed"]["record_files"]) +
                        f" | {sum(x['application_id'] != MISSING_ID for x in item['applications'])} |")
    manifest.extend(["", "Each admitted source record needs its original ID and page, tab/row or document locator.",
                     "An input JSON wrapper is a secondary export, not proof of primary source verification.",
                     "No verification or privilege eligibility is inferred when the attester/criteria/roster evidence is missing.",
                     "","## Evidence blockers"])
    manifest.extend("- "+str(x) for x in (errors or ["None detected in supplied inputs"]))
    write(folder/"source-manifest.md","\n".join(manifest)+"\n")
    register=["# Practitioner register", "",
              "| Application ID | Revision | As-of status | Packet presentable | Activation |",
              "|---|---:|---|---|---|"]
    for item in real:
        register.append(f"| {item['application_id']} | {item['revision']} | {item['status']} | " +
                        f"{item['packet_presentable']} | {bool(item['activation'] and item['activation']['active_at_export'])} |")
    if not real:
        register.append("| No source-backed practitioner applications available | — | blocked | False | False |")
    write(folder/"practitioner-register.md","\n".join(register)+"\n")
    verification=["# Six-element verification report", "",
                  "Verification states are source-gated. Missing attester roster or applicant-routed responses never pass.", ""]
    for item in real:
        verification += [f"## {item['application_id']} — revision {item['revision']}", ""]
        verification.extend(f"- {k}: {v}" for k,v in item["elements"].items())
        verification.append("")
    if not real:
        verification.append("No real office export batch is present; no practitioner verification can be asserted.")
    write(folder/"verification-report.md","\n".join(verification)+"\n")
    decisions=["# Governing Body decisions and privileges", "",
               "Only separately admitted decisions can activate named privilege groups.", ""]
    for item in real:
        decisions.append(f"## {item['application_id']} revision {item['revision']}")
        decisions.extend(f"- {x['decision_id']}: {'admitted' if x['admitted'] else 'refused — '+x['reason']}"
                         for x in item["decisions"])
        decisions.append(f"- Approval: {item['approval_decision_id'] or 'none'}")
        decisions.append(f"- Activation: {json.dumps(item['activation'],sort_keys=True)}")
        decisions.append("")
    if not real:
        decisions.append("No committee outcomes were verified; no privileges activated.")
    write(folder/"privilege-decisions.md","\n".join(decisions)+"\n")
    logs=["# Credentialing run log",""]
    for item in snapshots:
        counts=Counter(x["status"] for x in item["applications"])
        logs.append(f"- Batch {item['batch']} ({item['as_of']}): "+json.dumps(dict(counts),sort_keys=True))
    logs.append("- No letters sent, primary-source queries issued, clinical judgments or committee approvals created by this tool.")
    write(folder/"run-log.md","\n".join(logs)+"\n")
    # Assignment-facing documents live in deliverables/, distinct from the
    # internal diagnostic snapshots: absent office exports are BLOCKED, not
    # successful business-state snapshots.
    write(deliverables/"run-log.md",
          "# Challenge E — Actual execution and source status\\n\\n"
          + "| Batch | Required as-of | Processing status | Evidence |\\n"
          + "|---|---|---|---|\\n"
          + "".join(f"| {i} | {day} | **BLOCKED** | No authentic office export batch or corresponding source tables accessible |\\n"
                    for i,day in enumerate(DATES,1))
          + "\\nCommands executed by GitHub Actions: "
          + "`python -m unittest discover -s tests -v`, "
          + "`python -m credentialing.engine --run`, "
          + "`python -m credentialing.engine --validate`.\\n\\n"
          + "The engine produces internal evidence-limited diagnostic snapshots "
          + "under `snapshots/` but those **are not** the assignment's sealed "
          + "`deliverables/snapshots/batch-0N.json` outputs. Those files are "
          + "not generated while the export batches are unavailable. "
          + "No genuine practitioner records were consumed.\\n\\n"
          + "The required actual entire.io session capture must be checked "
          + "against the original coding session; this self-authored run log "
          + "does not replace it.\\n")
    write(deliverables/"verification.md",
          "# Challenge E — Verification and source limits\\n\\n"
          + "**Result: BLOCKED for original-case verification.** No original "
          + "office export batch, attester table, privilege criteria or authority "
          + "roster could be inspected. No actual practitioner count, verification "
          + "result, committee decision, packet readiness or activation can "
          + "be independently checked.\\n\\n"
          + "## Independently recomputed check (synthetic tests only)\\n\\n"
          + "The inclusive gap between 2025-04-02 and 2025-11-30 contains "
          + "243 calendar days: April 2–30 (29) + May (31) + June (30) "
          + "+ July (31) + August (31) + September (30) + October (31) "
          + "+ November (30) = 243 days. This is greater than the "
          + "180-day Clinical Director threshold described in LARK-MSO-2026.1 "
          + "§3. This arithmetic was recomputed from calendar month lengths, "
          + "independently of the Skill's gap-merging function. The scenario "
          + "is **fictional test input**, not an office file.\\n\\n"
          + "## Checks on available evidence\\n\\n"
          + "- The original procedure is accessible at "
          + "https://docs.google.com/document/d/1v442U759TGLwnElS24xF1MmvovZjBSHy4KKe2Nl-GDk/edit\\n"
          + "- The unchanged snapshot.schema.json is checked by the Python "
          + "JSON Schema validator and a predecessor SHA-256 chain check.\\n"
          + "- Synthetic regression tests cover intake, evidence gating, "
          + "career gaps, reference eligibility and Governing Body activation.\\n"
          + "- The supplied three training-case exports and governing tables "
          + "remain missing; no assessor-facing source-backed snapshot is "
          + "declared sealed or supported.\\n\\n"
          + "## Pending required verification\\n\\n"
          + "On obtaining the three actual exports, process each against "
          + "the original source records; recompute at least one **real "
          + "case quantity** independently of the Skill and document "
          + "application ID, original page/row, governing rule, expected "
          + "versus actual result and any correction.\\n")
    # Keep the rule register in the exact assignment folder as well.
    write(deliverables/"rules.md", (folder/"rules.md").read_text(encoding="utf-8"))


def rules(root):
    text="""# Applied rules: LARK-MSO-2026.1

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
"""
    write(root/"outputs/rules.md",text)

def process(root=ROOT):
    root=Path(root)
    (root/"snapshots").mkdir(parents=True,exist_ok=True)
    deps, sources=load_governance(root)
    ledger=CaseLedger(*sources)
    batchbase=root/"source-inputs"/"office-exports"
    snapshots=[]
    paths=[]
    previous=None
    errors=[]
    schema=json.loads((root/"snapshot.schema.json").read_text(encoding="utf-8"))
    rules(root)
    for n,day in enumerate(DATES,1):
        files,documents,events,problems=load_batch(batchbase/f"batch-{n:02d}")
        errors.extend(f"Batch {n}: {x}" for x in problems)
        for row in events:
            ledger.admit(row,row["source_id"],row["locator"])
        apps=ledger.snapshot(day)
        outputpaths=[
            f"snapshots/snapshot-{n:02d}.json",
            "outputs/practitioner-register.md","outputs/verification-report.md",
            "outputs/privilege-decisions.md","outputs/source-manifest.md",
            "outputs/rules.md","outputs/run-log.md"
        ]
        snapshot=build_snapshot(n,day,previous,files,documents,outputpaths,apps)
        validate(snapshot,schema)
        path=root/f"snapshots/snapshot-{n:02d}.json"
        jsonwrite(path,snapshot)
        previous={"path":f"snapshots/snapshot-{n:02d}.json","sha256":sha256(path)}
        paths.append(path)
        snapshots.append(snapshot)
    errors+=ledger.issues
    report_outputs(root,snapshots,ledger.events,deps,errors)
    return paths

def verify(root=ROOT):
    root=Path(root)
    schema=json.loads((root/"snapshot.schema.json").read_text())
    prev=None
    for n in range(1,4):
        path=root/f"snapshots/snapshot-{n:02d}.json"
        obj=json.loads(path.read_text())
        validate(obj,schema)
        if obj["predecessor"]!=prev:
            raise ValueError("Predecessor chain invalid for "+path.name)
        prev={"path":f"snapshots/snapshot-{n:02d}.json","sha256":sha256(path)}
    return True

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--run",action="store_true")
    ap.add_argument("--validate",action="store_true")
    args=ap.parse_args()
    if args.validate:
        print(json.dumps({"valid":verify()}))
    elif args.run:
        paths=process()
        print(json.dumps({"snapshots":[str(p.relative_to(ROOT)) for p in paths],
                          "valid":verify()}))
    else:
        ap.print_help()

if __name__=="__main__":
    main()
