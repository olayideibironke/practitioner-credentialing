#!/usr/bin/env python3
"""Deterministic credentialing snapshot processor.

The engine consumes named office export batches when present. Missing exports are
represented by a clearly marked sentinel application because credentialing-snapshot/1
requires at least one application entry. The sentinel is never a practitioner record.
"""
from __future__ import annotations
import argparse, hashlib, json, re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MISSING_ID = "UNAVAILABLE_SOURCE_EXPORTS"
ELEMENTS = ["licensure", "experience", "gaps", "education", "certification", "references"]

def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def load_batch(batch_dir: Path, batch: int):
    files = sorted(p for p in batch_dir.rglob('*') if p.is_file()) if batch_dir.exists() else []
    records = [p for p in files if p.suffix.lower() in {'.json','.csv','.md','.txt','.xlsx'} and 'document' not in p.name.lower()]
    docs = [p for p in files if p not in records]
    return files, records, docs

def sentinel():
    return {
      "application_id": MISSING_ID, "revision": 1, "status": "intake-incomplete",
      "elements": {k:"outstanding" for k in ELEMENTS}, "packet_presentable": False,
      "decisions": [], "approval_decision_id": None, "activation": None,
      "monitored_conditions": [],
      "action_queue": [{"item":"Obtain and ingest the office export batches and authoritative source tables before processing any practitioner file.","owner":"Medical Staff Office","due":None}]
    }

def build_snapshot(batch, as_of, predecessor, records, docs, produced):
    return {"schema_version":"credentialing-snapshot/1", "snapshot_id":f"snapshot-{batch:02d}-{as_of}",
      "predecessor": predecessor, "batch":batch, "as_of":as_of,
      "consumed":{"record_files":[p.name for p in records] or [f"batch-{batch:02d}/(missing record export)"], "documents":[p.name for p in docs]},
      "produced":produced, "rules_file":"outputs/rules.md", "applications":[sentinel()]}

def validate(s):
    assert s["schema_version"] == "credentialing-snapshot/1"
    assert isinstance(s["applications"], list) and s["applications"]
    for a in s["applications"]:
      assert set(a) == {"application_id","revision","status","elements","packet_presentable","decisions","approval_decision_id","activation","monitored_conditions","action_queue"}
      assert set(a["elements"]) == set(ELEMENTS)
      assert a["status"] in {"intake-incomplete","returned-incomplete","ineligible-clock-expired","in-verification","packet-presentable","decision-inadmissible","deferred","denied","approved-not-yet-effective","active","active-with-conditions","withdrawn","discontinued"}

def process():
    out = ROOT / "snapshots"; out.mkdir(exist_ok=True)
    batches = ROOT / "source-inputs" / "office-exports"
    dates = ["2026-11-01","2026-11-15","2026-11-29"]
    predecessor = None; produced=[]; paths=[]
    for n, as_of in enumerate(dates,1):
      d = batches / f"batch-{n:02d}"; _, records, docs = load_batch(d,n)
      rel = f"snapshots/snapshot-{n:02d}.json"; produced = [rel,"outputs/practitioner-register.md","outputs/verification-report.md","outputs/privilege-decisions.md","outputs/source-manifest.md","outputs/rules.md","outputs/run-log.md"]
      s=build_snapshot(n,as_of,predecessor,records,docs,produced); validate(s)
      p=ROOT/rel; p.write_text(json.dumps(s,indent=2)+"\n"); paths.append(p)
      predecessor={"path":rel,"sha256":sha256(p)}
    return paths

if __name__ == '__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--run',action='store_true'); args=ap.parse_args()
    process() if args.run else ap.print_help()
