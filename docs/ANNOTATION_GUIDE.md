# Annotation guide

## Purpose

This guide explains how to review `reports/generated/audit_sample.csv` and the candidate audit
files. The automated checks compare document metadata with the Big Local News structured data, but
they do not prove that every event or person candidate extracted from body text is correct.

## Reviewer rules

1. Open the source URL and compare it with the stored evidence.
2. Label only what the release explicitly states.
3. Do not infer nationality, sex/gender, legal status, or identity from a name.
4. Keep allegation, charge, conviction, guilty plea, and sentence stages separate.
5. Treat an ICE statement as an attributed agency claim, not independent verification.
6. Do not use the dateline as the event location unless the body states that connection.
7. Preserve count qualifiers (`about`, `nearly`, `more than`, `at least`, ranges).

## Event definition

Count a candidate as a true positive when the sentence clearly states an action involving a person
or group and the assigned action/legal stage is correct.

- `arrest/apprehend` is not `charge`;
- `charge/indict` is not `convict`;
- `pleaded guilty/convicted` is not `sentenced`;
- `removed/deported` is distinct from detention or transfer;
- a historical comparison is still a mention but may not be the focal event.

Record a false negative for each qualifying action omitted by the candidate file.

## Person definition

Count a person candidate as correct only when:

- the name span denotes a person;
- the age is explicitly attached to that person;
- any residence/origin value matches the text and semantic relationship.

Officials quoted in a release are people but usually not enforcement targets. The person rows should
get a role label before being used for reporting.

## Document-level QA columns

| Column | Entry |
|---|---|
| `is_press_release_gold` | `yes`, `no`, or `uncertain` |
| `event_false_positives` | Integer count after reviewing all candidates for the document |
| `event_false_negatives` | Integer count of missing qualifying events |
| `person_false_positives` | Integer count |
| `person_false_negatives` | Integer count |
| `reviewer` | Reviewer name/initials |
| `reviewer_notes` | Ambiguity, corrections, and source issues |

The project also generates two row-level sheets:

- `event_candidate_audit.csv` exposes candidate IDs, provisional action/legal-stage/count fields,
  confidence, full evidence, offsets, and blank correction fields;
- `person_candidate_audit.csv` exposes candidate IDs, explicit person fields, confidence, full
  evidence, and blank role/event-relation fields.

Use `yes`, `no`, or `uncertain` in row-level truth fields. Never overwrite prediction columns;
record corrections in the adjacent `_gold` columns.

## Metrics

The document-level evaluator reports unweighted micro results:

```text
precision = TP / (TP + FP)
recall    = TP / (TP + FN)
F1        = 2 × precision × recall / (precision + recall)
```

Always report:

- numerator and denominator beside every percentage;
- the number of reviewed documents and reviewers;
- selection reasons represented in the QA queue;
- event type and legal stage from the row-level sheet;
- person role and relation accuracy from the row-level sheet;
- high-confidence-only versus all-candidate sensitivity only after row-level adjudication.

The evaluator calculates sample-level metrics once every required document-level cell is completed:

```bash
.venv/bin/ice-news-pipeline evaluate-audit reports/generated/audit_sample.csv
```

The fixed queue is a purposive challenge sample with a seeded-random component, not a probability
sample. Some edge cases were selected on purpose, and candidates are clustered within documents. Do
not attach a corpus confidence interval or describe these metrics as population estimates. For that,
draw a separate probability sample and use a document-cluster-aware estimator.

Do not call the layer validated if the sample was labeled by the pipeline author alone without
disclosing that limitation.
