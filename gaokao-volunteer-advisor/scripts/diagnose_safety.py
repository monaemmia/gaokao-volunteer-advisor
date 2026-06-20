"""Diagnose why can_be_safety is still 0."""
import json

r = json.load(open("evaluations/generated/case_400_vocational_result.json", encoding="utf-8"))

print("=== Checking S4/S5 units ===")
for risk in r["risk_results"]:
    level = risk["admission_risk"]
    if level in {"S4", "S5"}:
        uid = risk["unit_id"][-40:]
        adj = risk["adjustment_risk"]
        print(f"\n{uid}:")
        print(f"  admission_risk={level}, adjustment_risk={adj}")
        print(f"  can_be_safety={risk['can_be_safety']}, can_be_stable={risk['can_be_stable']}")
        print(f"  not_as_safety_reasons={risk.get('not_as_safety_reasons', [])}")
        print(f"  risk_tags={risk.get('risk_tags', [])}")
        print(f"  confidence={risk.get('confidence')}")

# Check hard_filter results for these units
print("\n=== Hard filter statuses ===")
statuses = {}
for h in r["hard_filter_results"]:
    s = h["status"]
    statuses[s] = statuses.get(s, 0) + 1
for s, c in sorted(statuses.items()):
    print(f"  {s}: {c}")

# Check a specific unit to see what's happening
print("\n=== Sample hard_filter result (qujing_med) ===")
for h in r["hard_filter_results"]:
    if "qujing_med" in h["unit_id"]:
        print(json.dumps(h, ensure_ascii=False, indent=2))
        break

# Check adjustment levels distribution
print("\n=== Adjustment risk distribution ===")
adj_dist = {}
for risk in r["risk_results"]:
    adj = risk["adjustment_risk"]
    adj_dist[adj] = adj_dist.get(adj, 0) + 1
for adj, c in sorted(adj_dist.items()):
    print(f"  {adj}: {c}")
