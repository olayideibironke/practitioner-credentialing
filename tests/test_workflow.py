"""All records in these tests are fictional and never submitted as office evidence."""
import unittest
from credentialing.workflow import CaseLedger, COMPLETENESS, ELEMENTS, career_gaps

def complete(cid="DEMO-001", rev=1, first="2026-10-01"):
    return {"event_id":f"A-{cid}-v{rev}","type":"application",
            "application_id":cid,"revision":rev,
            "received_at":first,"first_received_at":first,
            "requested_privileges":["PRIV-A"],
            "certifications":[{"board":"BOARD-A","verified":True}],
            "training_months":48,
            "completeness":{k:True for k in COMPLETENESS}}

def evidence(cid="DEMO-001",rev=1):
    return [
        {"event_id":"VERIFY-"+k,"type":"verification",
         "application_id":cid,"revision":rev,"element":k,
         "state":"resolved","attester":"trusted-"+k,
         "verified_at":"2026-10-15","date":"2026-10-15",
         "through_applicant":False}
        for k in ELEMENTS if k!="references"
    ]

def references(cid="DEMO-001",rev=1):
    return [
      {"event_id":"REF-"+str(i),"type":"reference",
       "application_id":cid,"revision":rev,"date":"2026-10-20",
       "signed_at":"2026-10-20","last_worked_at":"2026-09-01",
       "direct_source":True,"same_discipline":True,"relative_or_partner":False,
       "source_id":"peer-"+str(i)}
       for i in range(2)
    ]

def packet(cid="DEMO-001",rev=1):
    return {"event_id":"PKT-1","type":"packet",
            "application_id":cid,"revision":rev,
            "date":"2026-10-25","presentable":True}

def decision(cid="DEMO-001",rev=1,**overrides):
    value={"event_id":"GB-1","type":"decision",
           "application_id":cid,"revision":rev,"body":"Governing Body",
           "signatory":"GB-CHAIR","outcome":"approved",
           "date":"2026-10-27","effective_date":"2026-11-15",
           "privileges":["PRIV-A"]}
    return dict(value,**overrides)

def ledger(source=True):
    attest={k:{"trusted-"+k} for k in ELEMENTS} if source else None
    return CaseLedger(attesters=attest,
                      privileges={"PRIV-A":{"board":"BOARD-A","minimum_training_months":36}} if source else None,
                      authority={"Governing Body":{"signatories":["GB-CHAIR"]}} if source else None)

def admit(l,*events):
    for event in events:
        l.admit(event,"SYNTHETIC-TEST","test fixture only")

class RulesTests(unittest.TestCase):
    def test_gap_coverage_and_180_day_disposition_boundary(self):
        gaps=career_gaps(
            "2025-01-01",
            [{"start":"2025-01-02","end":"2025-02-28"},
             {"start":"2025-03-01","end":"2025-04-01"},
             {"start":"2025-12-01","end":None}],
            "2026-11-01",
            [{"start":"2025-04-02","end":"2025-11-30","written":True}])
        self.assertEqual(len(gaps),1)
        self.assertTrue(gaps[0]["explained"])
        self.assertTrue(gaps[0]["long_gap"])
        self.assertEqual(gaps[0]["start"],"2025-04-02")
        self.assertEqual(gaps[0]["end"],"2025-11-30")

    def test_unexplained_gap_returns_intake_incomplete(self):
        l=ledger()
        a=complete()
        a["professional_school_finished_at"]="2025-01-01"
        a["history"]=[{"start":"2025-01-02","end":"2025-02-01"},
                      {"start":"2025-05-01","end":None}]
        a["written_request_at"]="2026-10-20"
        admit(l,a,*evidence(),*references(),packet())
        s=l.snapshot("2026-11-01")[0]
        self.assertEqual(s["elements"]["gaps"],"return-incomplete")
        self.assertEqual(s["status"],"intake-incomplete")
        self.assertFalse(s["packet_presentable"])

    def test_unverified_board_or_training_blocks_privileges(self):
        l=ledger()
        a=complete()
        a["training_months"]=12
        admit(l,a,*evidence(),*references(),packet(),decision())
        s=l.snapshot("2026-11-01")[0]
        self.assertEqual(s["elements"]["certification"],"eligibility-question")
        self.assertIsNone(s["approval_decision_id"])

    def test_no_application_is_not_invented(self):
        self.assertEqual(ledger().snapshot("2026-11-01"),[])

    def test_missing_release_is_intake_blocker(self):
        l=ledger()
        a=complete();a["completeness"]["release_signed"]=False;a["written_request_at"]="2026-10-02"
        admit(l,a)
        first=l.snapshot("2026-11-01")[0]
        self.assertEqual(first["status"],"intake-incomplete")
        self.assertFalse(first["packet_presentable"])
        self.assertEqual(l.snapshot("2026-11-15")[0]["status"],"ineligible-clock-expired")

    def test_source_table_missing_does_not_promote_verifications(self):
        l=ledger(source=False)
        admit(l,complete(),*evidence(),*references(),packet(),decision())
        s=l.snapshot("2026-11-29")[0]
        self.assertFalse(s["packet_presentable"])
        self.assertIsNone(s["approval_decision_id"])
        self.assertIsNone(s["activation"])

    def test_applicant_carried_reply_not_psv(self):
        l=ledger()
        items=evidence();items[0]["through_applicant"]=True
        admit(l,complete(),*items,*references(),packet())
        s=l.snapshot("2026-11-01")[0]
        self.assertEqual(s["elements"]["licensure"],"outstanding")
        self.assertFalse(s["packet_presentable"])

    def test_without_two_peer_references_no_packet(self):
        l=ledger()
        admit(l,complete(),*evidence(),*references()[:1],packet())
        s=l.snapshot("2026-11-01")[0]
        self.assertEqual(s["elements"]["references"],"outstanding")
        self.assertFalse(s["packet_presentable"])

    def test_independently_presented_packet_required(self):
        l=ledger()
        admit(l,complete(),*evidence(),*references(),decision())
        s=l.snapshot("2026-11-01")[0]
        self.assertIsNone(s["activation"])
        self.assertFalse(s["packet_presentable"])

    def test_governing_body_activation_only_after_effective_date(self):
        l=ledger()
        admit(l,complete(),*evidence(),*references(),packet(),decision())
        first=l.snapshot("2026-11-01")[0]
        later=l.snapshot("2026-11-15")[0]
        self.assertTrue(first["packet_presentable"])
        self.assertEqual(first["status"],"approved-not-yet-effective")
        self.assertEqual(first["approval_decision_id"],"GB-1")
        self.assertFalse(first["activation"]["active_at_export"])
        self.assertEqual(later["status"],"active")
        self.assertEqual(later["activation"]["privileges"],["PRIV-A"])
        self.assertEqual(later["activation"]["cycle_end"],"2027-11-14")

    def test_recommendation_and_wrong_signatory_cannot_approve(self):
        l=ledger()
        bad=decision(signatory="UNAUTHORIZED")
        admit(l,complete(),*evidence(),*references(),packet(),bad)
        s=l.snapshot("2026-11-29")[0]
        self.assertEqual(s["status"],"decision-inadmissible")
        self.assertFalse(s["decisions"][0]["admitted"])
        self.assertIn("Signatory",s["decisions"][0]["reason"])
        self.assertIsNone(s["activation"])

    def test_later_revision_invalidates_prior_decision(self):
        l=ledger()
        app2=complete(rev=2,first="2026-11-10")
        app2["received_at"]="2026-11-10"
        admit(l,complete(),*evidence(),*references(),packet(),decision(),app2)
        s=l.snapshot("2026-11-29")[0]
        self.assertEqual(s["revision"],2)
        self.assertFalse(s["packet_presentable"])
        self.assertIsNone(s["approval_decision_id"])

    def test_duplicate_event_is_ignored(self):
        l=ledger()
        a=complete()
        admit(l,a,a)
        self.assertEqual(len(l.applications["DEMO-001"]),1)
        self.assertIn("Duplicate event ID",l.issues[0])

if __name__=="__main__":
    unittest.main()
