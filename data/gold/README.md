# Gold-label workspace

`annotation_template.csv` defines the reviewer columns but intentionally contains no claimed labels.
The full run writes a fixed-seed purposive QA queue to `reports/generated/audit_sample.csv` and
row-level `event_candidate_audit.csv` / `person_candidate_audit.csv` sheets. Copy reviewer
decisions into the template (or fill the generated blank gold columns) and preserve reviewer
identity/version.

Do not replace blank cells with model-generated judgments and describe them as human gold data.
See [`docs/ANNOTATION_GUIDE.md`](../../docs/ANNOTATION_GUIDE.md).
