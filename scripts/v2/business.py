"""Document-grounded research and verifiable business workflows."""

from random import Random
from .core import Task, encode

# Domain, applicable facts, decision, superseded guidance.
SOURCES = """invoice|Accounts payable|Pay within 30 calendar days of acceptance. Hold invoices without a purchase order.|PO-93 was accepted March 1 2026 for 8400 cents. A duplicate was received March 2.|due_date=2026-03-31;amount_cents=8400|Pay all copies on receipt
retention|Records management|Retain the latest 7 daily exports plus all month-end copies. Count overlapping copies once.|There are 3 month-end copies. One is among the latest seven exports.|keep=9;overlap=1|Keep only the latest 7
rpo|Disaster recovery|Maximum restore age is 45 minutes. Use the latest validated copy only.|At 12:00 UTC the 11:45 backup is unchecked. A restore of the 11:00 backup passed.|age_minutes=60;compliant=false|Use last job completion
shipping|Logistics|Freight is waived at 5000 cents after discounts. Otherwise add 600 cents.|Order 108 totals 5200 cents before a 300 cent discount.|freight_cents=600;total_cents=5500|Use pre-discount totals
energy|Facilities|Tariff is 20 cents per kWh at peak and 8 cents otherwise. Include both meters.|Peak meter increased by 17 kWh. Off-peak increased by 35 kWh.|cost_cents=620;usage_kwh=52|Flat tariff of 10 cents
availability|Service reporting|Objective is 99.9 percent. Exclude only approved maintenance failures and their requests.|Of 100100 requests, 190 failed including 100 maintenance requests, all failures.|eligible_failures=90;compliant=true|Count every outage
pension|Payroll|Employer matches 50 percent of contributions up to 6 percent of salary.|Period salary 400000 cents. Employee contributed 32000 cents.|eligible_cents=24000;match_cents=12000|Cap at four percent
inventory|Warehouse|Available units exclude reservations and quarantined stock. Reorder below 30.|On hand 72. Reserved 25. A separate batch of 18 is quarantined.|available=29;reorder=true|Use physical count
travel|Travel reimbursement|Reimburse lodging up to 15000 cents per night. Meals are excluded.|Two nights cost 18000 and 12000 cents respectively. Meals cost 1400 cents.|eligible_cents=27000;excluded_cents=4400|Average the nightly rates
funding|Grants|Award 40 percent of eligible cost up to 50000 cents. Marketing is excluded.|Project costs 160000 cents, including 20000 cents of marketing.|eligible_cents=140000;award_cents=50000|Award 50 percent without cap
contract|Procurement|Renew only if availability is at least 99.5 percent and the support response median is at most 60 minutes.|Availability was 99.7 percent. Response times in minutes were 55, 64, 120.|median_minutes=64;renew=false|Availability alone is sufficient
warranty|Returns|Full refund for defects reported within 14 elapsed days including day 14. No fee.|Delivery April 2 2026. Defect reported April 16 2026. Paid 7200 cents.|elapsed_days=14;refund_cents=7200|Only 10 days are covered
pipeline|Release engineering|Promote only if all required tests pass. Optional tests do not affect eligibility.|Required tests passed 98 and failed 2. Optional tests passed 20.|required_pass_pct=98;promote=false|At least 95 percent is enough
queue|Batch scheduling|A batch holds 48 jobs. All remaining jobs need a final partial batch.|143 submitted, 12 cancelled before scheduling.|batches=3;last_batch=35|Discard incomplete batches
capacity|Data storage|Trigger expansion at 85 percent of usable capacity, net of reserves.|Raw capacity 1200 GiB, reserve 200 GiB, used 810 GiB.|headroom_gib=40;expand_now=false|Use raw capacity
support|Customer care|Priority one requires more than 50 blocked accounts or an unavailable region.|Duplicate tickets exist. 48 distinct accounts are blocked and every region is up.|blocked=48;priority_one=false|Use raw ticket count
licensing|Seat management|Pay 800 cents per distinct active user monthly. Trial users are exempt.|90 active accounts belong to 80 distinct users. Five of those users are trial only.|billable=75;monthly_cents=60000|Bill per account
carbon|Sustainability|Report grams using region-specific intensity. East 200 grams per kWh, West 80.|East consumed 14 kWh. West consumed 20 kWh.|energy_kwh=34;grams=4400|Use East intensity globally
training|Learning operations|Completion requires all mandatory modules plus two electives.|Ana passed 5 of 5 mandatory modules and 1 elective. Two other electives are pending.|remaining_electives=1;complete=false|One elective is sufficient
forecast|Demand planning|Forecast next month using the last three completed months with weights 1,2,3 in chronological order.|Completed monthly counts were 60, 90 and 120. Current partial month shows 150.|forecast=100;months=3|Use the current partial month"""


def research():
    import json

    rows = [s.split("|") for s in SOURCES.splitlines()]
    for name, domain, policy, report, answers, old in rows:
        rng = Random(name)
        result = {}
        for kv in answers.split(";"):
            k, v = kv.split("=")
            try:
                result[k] = json.loads(v)
            except ValueError:
                result[k] = v
        docs = []

        def insert(title, text):
            code = f"D{rng.getrandbits(36):09x}"
            docs.append(f"[{code}] {title} — {text}")
            return code

        result["policy_id"] = insert(domain + " / approved policy", policy)
        result["record_id"] = insert(domain + " / signed report", report)
        insert(domain + " / withdrawn policy", old)
        insert(
            domain + " / proposal pending approval",
            old + ". Proposed for the next cycle only.",
        )
        for i in range(4):
            for n, d, p, r, _, o in rows:
                if n != name:
                    insert(
                        f"{d} / archive {i + 1}",
                        rng.choice([p, r, o])
                        + " Archive retained for audit. No current authority.",
                    )
        rng.shuffle(docs)
        prompt = (
            f"Prepare the {domain} decision from this synthetic document set. Apply only the approved policy to the signed report. Return a JSON object with exactly {', '.join(result)}. Cite the two source IDs without brackets. Use numeric amounts, boolean decisions and ISO dates. No prose.\n"
            + "\n".join(docs)
        )
        yield Task("research", name, prompt, encode(result), tier="Expert")


# Every exercise describes an independently checkable output contract.
CASES = """invoice_lines|Invoice A71. 3 units at 1299 cents and 2 at 400. Credit 200 cents. Give invoice, subtotal and net in cents.|{"invoice":"A71","subtotal":4697,"net":4497}
duplicate_bill|Bills (vendor,id,cents): X 3 200, X 4 200, X 3 200, Y 3 100. Deduplicate by vendor and ID. Give unique_count and total_cents.|{"unique_count":3,"total_cents":500}
tax|Net cents 1005 and 1005. Apply 10 percent tax per line with half cents rounded up. Give tax_cents and gross_cents.|{"tax_cents":202,"gross_cents":2212}
reconcile|Bank: A=500 B=400 C=200. Books: A=500 B=450 D=100. Return sorted arrays bank_only, books_only and mismatched of IDs.|{"bank_only":["C"],"books_only":["D"],"mismatched":["B"]}
triage|All checkout transactions fail in production. Workaround absent. Assign queue payments or account, priority P1 for full outage else P2, and boolean page.|{"queue":"payments","priority":"P1","page":true}
mail_thread|09:00 Eva requests 12 seats. 09:10 Mo approves 10. 09:30 Eva accepts. Return requester, approved_seats and approver.|{"requester":"Eva","approved_seats":10,"approver":"Mo"}
meeting|Lee proposed Friday. Jo decided Monday. Kim owns testing, Lee owns rollout. Return day, testing_owner, rollout_owner.|{"day":"Monday","testing_owner":"Kim","rollout_owner":"Lee"}
unassigned|Minutes say a replacement is needed. No owner or deadline was agreed. Return owner and deadline as null if absent, and needs_followup as a boolean.|{"owner":null,"deadline":null,"needs_followup":true}
schedule|Free UTC intervals in hours: Ana 8-11 and 14-17, Bo 10-12 and 15-17. Earliest common two-hour meeting. Return start and end as integer hours.|{"start":15,"end":17}
timezone|Call at local time 2026-02-02 23:30 with offset UTC-05:00. Convert to UTC. Give date YYYY-MM-DD and time HH:MM.|{"date":"2026-02-03","time":"04:30"}
ticket_merge|Tickets T1 and T3 share trace a. T2 has trace b. Merge per trace into the smallest ticket ID. Return a JSON mapping from each original ID to its canonical ID.|{"T1":"T1","T2":"T2","T3":"T1"}
shipment|Order: 9 red and 7 blue. Shipped: 6 red and 4 blue. Two unshipped blue cancelled. Give red and blue outstanding.|{"red":3,"blue":1}
approval|Expense 5200 cents. Automatic limit 5000. Manager absent, delegate Pat active. Give route (auto, delegate or hold), owner and cents.|{"route":"delegate","owner":"Pat","cents":5200}
discount|Cart 8000 cents. Apply 20 percent then subtract 500 cents. Give payable and saved in cents.|{"payable":5900,"saved":2100}
stock_transfer|A has 16 units and must retain 9. B has 2 and needs 11. Transfer as many as possible. Return moved, remaining_shortage and a_after.|{"moved":7,"remaining_shortage":2,"a_after":9}
payroll|A worked 44 hours at 2000 cents. Overtime above 40 is paid at 1.5 times. Give regular_cents, overtime_cents, total_cents.|{"regular_cents":80000,"overtime_cents":12000,"total_cents":92000}
contract_fields|Agreement C9 started 2025-01-01. Signed addendum moves expiration from 2026-01-01 to 2026-04-30. Renewal unspecified. Return id, end, auto_renew (null if absent).|{"id":"C9","end":"2026-04-30","auto_renew":null}
data_quality|Records a:3, b:missing, c:-1, d:0, e:missing. Values must be nonnegative. Return sorted missing and invalid ID arrays separately.|{"missing":["b","e"],"invalid":["c"]}
email_es|Pedido 247. Se solicitaron ocho unidades, llegaron cinco. No solicitar reembolso, enviar el resto. Return numeric order, missing and boolean refund.|{"order":247,"missing":3,"refund":false}
email_de|Auftrag 182 wurde storniert. Ersatzauftrag 183 gilt für zwölf Geräte. Return numeric cancelled, active and units.|{"cancelled":182,"active":183,"units":12}
email_fr|Livraison prévue mardi, reportée à jeudi. Le client accepte six colis au lieu de huit. Return day in English and packages as a number.|{"day":"Thursday","packages":6}
catalog_lookup|Current manual revision 5: standard returns 21 days, premium 45. Revision 4: all 30. Premium client. Return days and revision.|{"days":45,"revision":5}
policy_conflict|Two signed current memos specify different limits, neither supersedes the other. Return limit (null when unresolved) and escalate (boolean).|{"limit":null,"escalate":true}
tool_calendar|Simulate create_event(title,start_utc,minutes). Book Review at 2026-06-01 13:00 UTC for 45 minutes. Return tool and args. Use ISO YYYY-MM-DDTHH:MMZ.|{"tool":"create_event","args":{"title":"Review","start_utc":"2026-06-01T13:00Z","minutes":45}}
tool_search|Simulate search_orders(customer,status,limit). Latest three open orders for Kai. Return tool and args with status lowercase.|{"tool":"search_orders","args":{"customer":"Kai","status":"open","limit":3}}
tool_abstain|Simulate book_room(room,day). Room Cedar was specified, day absent. Return tool as null and missing as a list when required fields are absent.|{"tool":null,"missing":["day"]}
workflow|Initial ticket open. Valid transitions open to assigned, assigned to resolved. Apply resolve, assign, resolve. Ignore invalid operations. Return final state and rejected count.|{"state":"resolved","rejected":1}
refund_workflow|Initial balance 900. Refund requests (id,cents) r1 200, r1 200, r2 800. Apply once per id and reject overdrafts. Return balance and arrays applied and rejected, omitting duplicates.|{"balance":700,"applied":["r1"],"rejected":["r2"]}
delivery_sla|Submitted 09:15. Completed 11:05. Approved pause 09:30 to 09:55. SLA 90 active minutes. Return active_minutes and breached.|{"active_minutes":85,"breached":false}
conversion|Visitors A,B,C,A,D. Purchasers A,A,C. Return unique_visitors, unique_buyers and conversion_pct as a number.|{"unique_visitors":4,"unique_buyers":2,"conversion_pct":50}
churn|Opening accounts a,b,c,d. Closing b,d,e. Return lost and new as sorted arrays and churn_pct based on opening count.|{"lost":["a","c"],"new":["e"],"churn_pct":50}
cost_split|Split 1000 cents equally among A B C. Allocate remainder alphabetically. Return a mapping from each letter to integer cents.|{"A":334,"B":333,"C":333}
forecast_bias|Forecasts 10,20,30. Actuals 12,18,36. Return mean_absolute_error rounded to two decimals and total_actual_minus_forecast.|{"mean_absolute_error":3.33,"total_actual_minus_forecast":6}
weighted_quality|Plant A passes 90 of 100, B passes 1 of 30. Return total_inspected and combined_pass_pct as a number.|{"total_inspected":130,"combined_pass_pct":70}
dispatch|Job needs 7 units and skill X. Workers Ana X 6, Bo Y 8, Cy X 9. Return worker and free_after.|{"worker":"Cy","free_after":2}
dependency_plan|Steps D needs B and C. B needs A. C needs A. Return batches as earliest parallel groups of step letters, alphabetical within each group.|{"batches":[["A"],["B","C"],["D"]]}
version_compare|Supported versions at least 3.9 and below 4.0. Inventory a=3.8,b=3.10,c=4.0,d=3.9. Return supported and unsupported sorted ID arrays.|{"supported":["b","d"],"unsupported":["a","c"]}
table_extract|Report columns Q1 Q2 Q3. Revenue 10 14 17. Costs 7 9 10. Return profit as an array and highest_quarter as a Q label.|{"profit":[3,5,7],"highest_quarter":"Q3"}
source_priority|ERP authoritative quantity=15 refreshed at 09:00. Cache quantity=17 refreshed at 09:05. Policy prefers ERP when younger than 15 minutes. Now 09:10. Return source and quantity.|{"source":"ERP","quantity":15}
incident_handoff|Handoff: export paused 09:00, resumed 09:40, reconciliation pending with Ava. Return downtime_minutes, owner and fully_closed as boolean for the last field.|{"downtime_minutes":40,"owner":"Ava","fully_closed":false}"""


def tasks():
    import json

    yield from research()
    for row in CASES.splitlines():
        name, prompt, answer = row.split("|")
        yield Task(
            "enterprise",
            name,
            prompt
            + "\nReturn exactly one JSON object, no markdown. Preserve field names and case. Use JSON numbers for quantities.",
            encode(json.loads(answer)),
            tier="Standard",
        )
