"""Source-gated credentialing decisions for LARK-MSO-2026.1.

No assumed evidence or committee judgment. Input event records must carry a
provenance locator and a revision. Real hospital records stay out of public Git.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date, timedelta
import calendar
import json

ELEMENTS = ("licensure", "experience", "gaps", "education", "certification", "references")
COMPLETENESS = ("application_signed", "release_signed", "privileges_requested",
                "current_cv", "practice_answers", "history_and_gap_explanations",
                "two_referees", "affiliation_contacts", "all_credentials_declared")
APPROVING = {"approved", "approved-with-conditions"}
OUTCOMES = APPROVING | {"deferred-pending-information", "denied", "recommended", "not recommended"}
STATE_OPTIONS = {"resolved", "outstanding", "finding", "discrepancy",
                 "return-incomplete", "routed-to-clinical-director", "eligibility-question"}
TERMINAL = {"withdrawn", "discontinued"}

def parse_day(v):
    return date.fromisoformat(str(v)[:10])

def anniversary(day, years):
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, month=2, day=28)

def career_gaps(graduated_at, history, as_of, explanations=()):
    """Inclusive interval merge; never decide whether a written explanation is persuasive."""
    start = parse_day(graduated_at) + timedelta(days=1)
    end = parse_day(as_of)
    intervals = []
    for row in history:
        try:
            a = parse_day(row["start"])
            b = parse_day(row["end"]) if row.get("end") else end
        except (KeyError, ValueError, TypeError):
            return [{"start":start.isoformat(),"end":end.isoformat(),
                     "days":None,"explained":False,"long_gap":False,
                     "invalid_source_history":True}]
        if a <= b:
            intervals.append((max(a,start),min(b,end)))
    intervals.sort()
    merged = []
    for a,b in intervals:
        if a>end or b<start:
            continue
        if merged and a <= merged[-1][1] + timedelta(days=1):
            merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else:
            merged.append((a,b))
    holes=[]
    cursor=start
    for a,b in merged + [(end + timedelta(days=1),end + timedelta(days=1))]:
        left,right=cursor,a-timedelta(days=1)
        if left<=right and (right-left).days+1>=30:
            explained=False
            for ex in explanations:
                try:
                    explained |= bool(ex.get("written") and parse_day(ex["start"])<=left and
                                      parse_day(ex["end"])>=right)
                except (KeyError,ValueError,TypeError):
                    pass
            holes.append({"start":left.isoformat(),"end":right.isoformat(),
                          "days":(right-left).days+1,"explained":explained,
                          "long_gap":(right-left).days+1>=180})
        cursor=max(cursor,b+timedelta(days=1))
    return holes

def action(item, owner="Medical Staff Office", due=None):
    return {"item": str(item), "owner": owner, "due": due}

class CaseLedger:
    def __init__(self, attesters=None, privileges=None, authority=None):
        self.applications = defaultdict(dict)
        self.events = defaultdict(list)
        self.global_ids = set()
        self.issues = []
        self.attesters = attesters
        self.privileges = privileges
        self.authority = authority

    def admit(self, e, source_id, locator):
        if not isinstance(e, dict) or not e.get("event_id") or not e.get("application_id"):
            self.issues.append("Event missing stable ID/application ID; rejected")
            return
        if e["event_id"] in self.global_ids:
            self.issues.append("Duplicate event ID " + str(e["event_id"]) + " ignored")
            return
        self.global_ids.add(e["event_id"])
        e = dict(e, _source_id=source_id, _locator=locator)
        cid, kind = e["application_id"], e.get("type")
        if kind == "application":
            rev = e.get("revision")
            if not isinstance(rev, int) or rev < 1 or rev in self.applications[cid]:
                self.issues.append("Invalid/duplicate application revision for " + cid)
                return
            self.applications[cid][rev] = e
        elif kind in ("verification", "reference", "disposition", "decision",
                      "withdrawal", "condition-satisfied", "reconciliation",
                      "outreach", "packet"):
            self.events[cid].append(e)
        else:
            self.issues.append("Unrecognized event kind " + str(kind) + " for " + cid)

    def _verification(self, application, events, as_of, actions):
        rev = application["revision"]
        elements = {name: "outstanding" for name in ELEMENTS}
        original = parse_day(application.get("first_received_at") or application.get("received_at"))
        evidence = [x for x in events if x.get("type") == "verification" and x.get("revision") == rev]
        dispositions = {x.get("element"):x for x in events
                        if x.get("type") == "disposition" and x.get("revision") == rev
                        and x.get("signed_by") == "Clinical Director"
                        and parse_day(x.get("date")) <= as_of}
        for name in ELEMENTS:
            records = [x for x in evidence if x.get("element") == name]
            if not records:
                actions.append(action("Obtain admissible " + name + " verification"))
                continue
            latest = records[-1]
            state = latest.get("state")
            if state not in STATE_OPTIONS:
                actions.append(action("Invalid " + name + " evidence state; recheck original"))
                continue
            if latest.get("through_applicant"):
                actions.append(action("Applicant-mediated " + name + " evidence is inadmissible; contact source directly"))
                continue
            if self.attesters is None or latest.get("attester") not in self.attesters.get(name, ()):
                actions.append(action("Check " + name + " source against missing/closed attester table"))
                continue
            if not latest.get("verified_at") or parse_day(latest["verified_at"]) < original or parse_day(latest["verified_at"]) > as_of:
                actions.append(action(name + " verification outside usable window"))
                continue
            if latest.get("expires_at") and parse_day(latest["expires_at"]) < as_of:
                actions.append(action("Renew expired " + name + " verification"))
                continue
            if state == "finding" and name in ("licensure", "gaps"):
                elements[name] = "finding" if (name=="licensure" or name in dispositions) else "routed-to-clinical-director"
                if name not in dispositions:
                    actions.append(action("Clinical Director disposition required for " + name))
            elif state in ("discrepancy", "routed-to-clinical-director", "eligibility-question"):
                elements[name] = state
                actions.append(action("Resolve " + state + " in " + name))
            else:
                elements[name] = state
        # A verification that has been superseded by a later revision cannot be
        # promoted without source-mapped unchanged-entry proof.
        for x in events:
            if x.get("type") == "reconciliation" and x.get("revision") == rev:
                if x.get("changed_element") in elements:
                    elements[x["changed_element"]] = "outstanding"
                    actions.append(action("Reverify changed " + x["changed_element"] + " entry"))
        return elements, dispositions

    def _references(self, application, events, as_of, actions, elements):
        rev = application["revision"]
        refs = [x for x in events if x.get("type") == "reference" and x.get("revision") == rev]
        eligible = []
        for x in refs:
            try:
                signed = parse_day(x.get("signed_at"))
                last = parse_day(x["last_worked_at"]) if x.get("last_worked_at") else signed
                # Years are calendar years; anniversary clamped on 29 February.
                current = as_of <= anniversary(signed, 2)
                worked = signed <= anniversary(last, 2)
                qualified = (x.get("direct_source") is True and x.get("same_discipline") is True
                             and x.get("relative_or_partner") is False
                             and current and worked
                             and x.get("signed_at") and x.get("source_id"))
            except (ValueError, TypeError, KeyError):
                qualified = False
            if qualified:
                eligible.append(x)
        if len({r["source_id"] for r in eligible}) >= 2 and self.attesters is not None:
            elements["references"] = "resolved"
        else:
            elements["references"] = "outstanding"
            actions.append(action("Obtain two eligible, signed, current direct-source peer references"))
        attempts = [x for x in events if x.get("type") == "outreach"
                    and x.get("element") == "references" and x.get("revision") == rev]
        if attempts:
            first = min(parse_day(x["date"]) for x in attempts)
            if as_of >= first + timedelta(days=64) and elements["references"] != "resolved":
                actions.append(action("Reference is 64+ days overdue; request additional referee", "Applicant"))
        return elements

    def _decisions(self, application, events, as_of, packet, actions):
        rev = application["revision"]
        records = [x for x in events if x.get("type") == "decision"
                   and parse_day(x.get("date")) <= as_of]
        observed = []
        governing = None
        seen_gb = {}
        for x in records:
            ident, outcome, body = x.get("event_id"), x.get("outcome"), x.get("body")
            reason = None
            day = parse_day(x["date"])
            if self.authority is None:
                reason = "Authority roster unavailable: signatory cannot be verified"
            elif outcome not in OUTCOMES:
                reason = "Outcome is not in the approved list"
            elif body not in self.authority:
                reason = "Body not authorized by roster"
            elif x.get("signatory") not in self.authority[body].get("signatories", []):
                reason = "Signatory not authorized on decision date"
            elif body != "Governing Body" and outcome in APPROVING | {"denied","deferred-pending-information"}:
                reason = "Only the Governing Body may decide this outcome"
            elif body == "Governing Body" and outcome in {"recommended", "not recommended"}:
                reason = "Governing Body cannot issue recommendation-only outcome"
            elif x.get("revision") != rev:
                reason = "Decision references superseded or incorrect application revision"
            elif x.get("application_id") != application["application_id"]:
                reason = "Decision has different applicant identity"
            elif not packet or not any(p.get("type") == "packet" and p.get("revision") == rev
                                       and p.get("presentable") is True and p.get("date")
                                       and parse_day(p["date"]) < day for p in events):
                reason = "No independently recorded presentable packet for this revision before decision date"
            elif outcome in OUTCOMES - {"approved","recommended"} and not x.get("reason"):
                reason = "Reason required for non-plain approval or negative recommendation"
            elif body == "Governing Body" and rev in seen_gb and x.get("supersedes") != seen_gb[rev]:
                reason = "Second Governing Body decision lacks supersedes reference"
            elif outcome in APPROVING and (
                not x.get("privileges") or self.privileges is None
                or not set(x["privileges"]) <= set(application.get("requested_privileges") or [])
                or not set(x["privileges"]) <= set(self.privileges)
            ):
                reason = "Granted groups not verified against requested published criteria"
            observed.append({"decision_id":ident,"admitted":reason is None,"reason":reason})
            if reason:
                actions.append(action("Review inadmissible decision " + str(ident) + ": " + reason))
                continue
            if body == "Governing Body":
                seen_gb[rev] = ident
                governing = x
        return observed, governing

    def snapshot(self, as_of):
        today = parse_day(as_of)
        output = []
        for cid, versions in sorted(self.applications.items()):
            prior = [x for x in versions.values() if parse_day(x.get("received_at")) <= today]
            if not prior:
                continue
            app = max(prior,key=lambda x:x["revision"])
            rev = app["revision"]
            events = [x for x in self.events[cid]
                      if x.get("date") is None or parse_day(x["date"]) <= today]
            actions = []
            checklist = app.get("completeness")
            missing = ([x for x in COMPLETENESS if not checklist.get(x)] if isinstance(checklist,dict)
                       else list(COMPLETENESS))
            signed_release = isinstance(checklist,dict) and checklist.get("release_signed") is True
            gaps = None
            if app.get("professional_school_finished_at") and isinstance(app.get("history"),list):
                gaps = career_gaps(app["professional_school_finished_at"], app["history"], today,
                                   app.get("gap_explanations") or [])
                if any(not g["explained"] for g in gaps):
                    if "history_and_gap_explanations" not in missing:
                        missing.append("history_and_gap_explanations")
                    actions.append(action("Return unexplained 30+ day gap to applicant for written explanation"))
                for g in gaps:
                    if g["long_gap"]:
                        actions.append(action("Refer 180+ day gap to Clinical Director: "+g["start"]+" to "+g["end"]))
            if missing:
                actions.append(action("Request missing intake items in writing: " + ", ".join(missing), "Applicant"))
            elements = {x:"outstanding" for x in ELEMENTS}
            packet = False
            terminal = next((x for x in reversed(events)
                             if x.get("type") == "withdrawal" and x.get("revision") == rev),None)
            if not signed_release:
                actions.append(action("Signed authorization missing; no primary-source requests permitted"))
            else:
                elements, dispositions = self._verification(app, events, today, actions)
                elements = self._references(app, events, today, actions, elements)
                if gaps is not None and any(not g["explained"] for g in gaps):
                    elements["gaps"] = "return-incomplete"
                elif gaps is not None and any(g["long_gap"] for g in gaps):
                    has_long_disposition = any(
                        e.get("type") == "disposition" and e.get("revision")==rev
                        and e.get("element") == "gaps"
                        and e.get("signed_by") == "Clinical Director" for e in events)
                    elements["gaps"] = "finding" if has_long_disposition else "routed-to-clinical-director"
                if self.privileges is None:
                    elements["certification"] = "eligibility-question"
                    actions.append(action("Current privilege criteria unavailable; no grant eligibility determined"))
                elif not set(app.get("requested_privileges",[])) <= set(self.privileges):
                    elements["certification"] = "eligibility-question"
                    actions.append(action("Unsupported requested privilege group; route eligibility to Clinical Director"))
                else:
                    certs = {str(x.get("board")) for x in (app.get("certifications") or [])
                             if x.get("verified") is True}
                    training = app.get("training_months")
                    unsupported=[]
                    for group in app.get("requested_privileges", []):
                        requirement=self.privileges[group]
                        boards=requirement.get("boards") or [requirement.get("board")]
                        minimum=requirement.get("minimum_training_months")
                        if not certs.intersection(set(str(x) for x in boards if x)):
                            unsupported.append(group+": board")
                        if not isinstance(training,int) or not isinstance(minimum,int) or training < minimum:
                            unsupported.append(group+": minimum training")
                    if unsupported:
                        elements["certification"] = "eligibility-question"
                        actions.append(action("Privilege support not demonstrated: "+", ".join(unsupported),
                                              "Clinical Director"))
                packet = (not missing and
                          all(value in ("resolved","finding") for value in elements.values()) and
                          all(x not in ("routed-to-clinical-director","discrepancy") for x in elements.values()) and
                          any(x.get("type") == "packet" and x.get("revision") == rev
                                  and x.get("presentable") is True and x.get("date")
                                  and parse_day(x["date"]) <= today for x in events) and
                          not any(value == "finding" for name,value in elements.items()
                                  if name == "licensure" and name not in dispositions))
            status = "in-verification"
            if missing:
                letter = app.get("written_request_at")
                if letter:
                    deadline = parse_day(letter) + timedelta(days=30)
                    if today > deadline:
                        status = "ineligible-clock-expired"
                    else:
                        status = "intake-incomplete"
                        actions.append(action("Written intake response deadline", "Applicant", deadline.isoformat()))
                else:
                    status = "returned-incomplete"
                    actions.append(action("Send missing-item request; clock cannot start before documented letter"))
            elif packet:
                status = "packet-presentable"
            observed, governing = self._decisions(app, events, today, packet, actions)
            approval = None
            activation = None
            monitored = []
            if terminal:
                status = "discontinued" if terminal.get("reason_code") == "clinical-director-discontinuation" else "withdrawn"
            elif not missing and governing:
                if governing["outcome"] == "denied":
                    status = "denied"
                elif governing["outcome"] == "deferred-pending-information":
                    status = "deferred"
                    actions.append(action("Chase specific Governing Body deferred information"))
                elif governing["outcome"] in APPROVING:
                    approval = governing["event_id"]
                    effective = parse_day(governing.get("effective_date") or governing["date"])
                    cycle_end = anniversary(effective,1) - timedelta(days=1)
                    activation = {"active_at_export":effective <= today,
                                  "effective_date":effective.isoformat(),
                                  "cycle_end":cycle_end.isoformat(),
                                  "privileges":list(governing["privileges"])}
                    for cond in governing.get("conditions") or []:
                        if not cond.get("condition") or not cond.get("due"):
                            actions.append(action("Incomplete approval condition; obtain signed due date"))
                            continue
                        satisfied = any(x.get("type") == "condition-satisfied"
                                        and x.get("condition") == cond["condition"]
                                        and x.get("decision_id") == approval
                                        for x in events)
                        if not satisfied:
                            monitored.append({"condition":cond["condition"],"due":cond["due"]})
                    status = ("approved-not-yet-effective" if effective > today else
                              "active-with-conditions" if monitored else "active")
            elif not missing and any(not x["admitted"] for x in observed):
                status = "decision-inadmissible"
            output.append({
                "application_id":cid,"revision":rev,"status":status,
                "elements":elements,"packet_presentable":packet,
                "decisions":observed,"approval_decision_id":approval,
                "activation":activation,"monitored_conditions":monitored,
                "action_queue":actions
            })
        return output
