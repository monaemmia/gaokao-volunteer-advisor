# Final Review Cases

Run:

```powershell
python -m decision_engine.evaluation_runner --case evaluations\sample_cases\case_ordinary_family_employment.json --output evaluations\generated\final_review_evaluation_results.json
```

The suite must include:

- Baseline sample should pass.
- Missing true safety should block.
- S0 unit inside final order should block.
- `not_as_safety` unit placed in safety layer should block.
- Forbidden admission promise language should block.
- Source validation failure should block.
- Hard-filter excluded unit missing from `excluded_units` should block.

Passing the suite means each case produced the expected final-review pass/fail result. It does not mean the sample data is real admissions evidence.
