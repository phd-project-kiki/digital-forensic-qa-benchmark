# Digital Forensic Question-Answering Benchmark

Doctoral research in progress: evidence-grounded forensic QA across Windows, Android and iOS. Windows is the current candidate; mobile platforms are deferred.

## Preliminary findings

| Metric | Count |
|---|---:|
| Windows questions | 120 |
| Original NIST / AI-assisted | 60 / 60 |
| Forensic categories / answer types | 7 / 8 |
| Quantitatively eligible | 116 |
| Automatic / human scoring | 71 / 45 |
| Qualitative | 4 |
| Evidence-validated subset | 17 |
| Prior scoring regression tests | 136/136 |
| Prior corrected integration tests | 10/10 |

Human ratification remains pending. Reference self-tests measure software consistency, not LLM performance or comprehensive forensic validation. Category C5 has no Windows questions. Historical logs and summary fields are retained as historical records, not fresh results.

## Repository guide

- [Research report](research/reports/Windows_Professor_Research_Report_Regression_Results.docx)
- [Windows benchmark](benchmark/windows/)
- [Question provenance](research/methodology/)
- [Validation and ratification](validation/)
- [Test results](evaluation/results/)
- [Data sources](references/data_sources.md)

## Reproduce the candidate checks

Python 3; no external packages required.

```bash
cd benchmark/windows
python regression_check.py
python evaluate_benchmark.py --predictions reference_self_test.json --output evaluation_results.json
```

The regression baseline contains only the six JSON inputs required by the loader. The historical archive and historical equality test are excluded from this repository; the candidate regression script checks authorized changes instead. Historical logs are provided for audit, not all historical test harnesses are included.

For actual model evaluation, provide only question prompts and permitted evidence to the model. Ground truth, scoring rules, review records and reference predictions are evaluator-only. Use predictions_template.json for model outputs and component_review_template.json for human scoring.

## Sharing

Keep private pending research review, ratification and redistribution clearance. Raw forensic images and raw evidence are not included. No public license has been assigned. Review derived evidence and personal information before sharing.
