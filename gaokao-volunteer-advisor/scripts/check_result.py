"""Quick check of pipeline output key metrics."""
import json

r = json.load(open("evaluations/generated/case_400_vocational_result.json", encoding="utf-8"))
s = r["summary"]

print("=== Summary ===")
for k, v in s.items():
    print(f"  {k}: {v}")

print("\n=== fit_score school_platform samples ===")
for f in r["fit_scores"][:5]:
    uid = f["unit_id"][-30:]
    sp = f["scores"]["school_platform"]
    ci = f["scores"]["city_industry_fit"]
    total = f["total_score"]
    print(f"  {uid}: sp={sp}, city={ci}, total={total}")
print("...")

# Show vocational units specifically
print("\n=== Vocational fit scores ===")
voc_units = [f for f in r["fit_scores"] if "college" in f["unit_id"]
             or "mechanical" in f["unit_id"] or "energy" in f["unit_id"]
             or "tourism" in f["unit_id"] or "forestry" in f["unit_id"]
             or "textile" in f["unit_id"] or "agriculture" in f["unit_id"]
             or "land_resources" in f["unit_id"] or "judicial" in f["unit_id"]
             or "transportation" in f["unit_id"]]
for f in voc_units:
    uid = f["unit_id"][-40:]
    sp = f["scores"]["school_platform"]
    ci = f["scores"]["city_industry_fit"]
    me = f["scores"]["major_exit_fit"]
    total = f["total_score"]
    print(f"  {uid}: sp={sp}, city={ci}, major_exit={me}, total={total}")

print("\n=== Risk Summary ===")
safety = sum(1 for x in r["risk_results"] if x["can_be_safety"])
stable = sum(1 for x in r["risk_results"] if x["can_be_stable"])
rush = sum(1 for x in r["risk_results"] if x["can_be_rush"])
print(f"  can_be_safety: {safety}")
print(f"  can_be_stable: {stable}")
print(f"  can_be_rush: {rush}")

print("\n=== Plan comparison (first 5 volunteers each) ===")
for plan in r["volunteer_plan"]["plans"]:
    print(f"--- {plan['plan_name']} ({plan['strategy_type']}) ---")
    for v in plan["volunteers"][:5]:
        reason = v["recommendation_reason"][:80]
        print(f"  {v['order']}. [{v['category']}] {v['university_name'][:20]} | {v['admission_risk']} | {reason}")
    print()

print("=== Final Review ===")
fr = r["final_review"]
print(f"  passed={fr['passed']}, blocking={len(fr.get('blocking_issues', []))}")
for bi in fr.get("blocking_issues", []):
    print(f"  BLOCKER: {bi}")
