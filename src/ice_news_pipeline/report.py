"""Human-readable validation, findings, and audit artifacts."""

from __future__ import annotations

import random
from collections import Counter, defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pandas as pd

from ice_news_pipeline.models import (
    DocumentRecord,
    EventCandidate,
    GateStatus,
    PersonCandidate,
    ValidationResult,
)


def _display(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.2%}"
    return str(value).replace("|", "\\|").replace("\n", " ")


def markdown_table(headers: list[str], rows: Iterable[Iterable[Any]]) -> str:
    header = "| " + " | ".join(headers) + " |"
    divider = "| " + " | ".join("---" for _ in headers) + " |"
    rendered = [
        "| " + " | ".join(_display(value) for value in row) + " |" for row in rows
    ]
    return "\n".join([header, divider, *rendered])


def _decision(validation: ValidationResult) -> str:
    if validation.status is GateStatus.FAIL:
        return "NOT READY — at least one automated release-level contract gate failed."
    if validation.status is GateStatus.WARN:
        return (
            "PASS WITH WARNINGS — prespecified automated contract thresholds passed; "
            "listed exceptions still require review."
        )
    return "PASS — all prespecified automated document-layer contract gates passed."


def write_validation_report(
    path: Path,
    validation: ValidationResult,
    documents: list[DocumentRecord],
    metadata: dict[str, Any],
) -> None:
    profile = validation.reference_profile
    document_profile = validation.document_profile
    accounting = validation.row_accounting
    quarantined = [doc for doc in documents if doc.parse_status.value == "quarantined"]
    invalid_modified = profile["invalid_modified_examples"]
    gate_rows = [
        (
            gate.name,
            gate.status.value.upper(),
            gate.observed,
            gate.requirement,
            gate.detail,
        )
        for gate in validation.gates
    ]
    metric_rows = [
        (
            metric.field,
            metric.reference_present,
            metric.extracted_present,
            metric.both_present,
            f"{metric.coverage:.2%}",
            (
                f"{metric.exact_matches}/{metric.both_present} ({metric.agreement:.2%})"
                if metric.both_present
                else "not measurable"
            ),
            metric.false_positives,
        )
        for metric in validation.field_metrics
    ]
    invalid_rows = [
        (item["url"], str(item["value"])[:180] + ("…" if len(str(item["value"])) > 180 else ""))
        for item in invalid_modified
    ]
    quarantine_rows = [
        (doc.input_url, doc.entity_bundle, "; ".join(doc.quality_flags)) for doc in quarantined
    ]
    body = validation.body_similarity
    review_issues = [
        issue
        for issue in validation.issues
        if issue.get("type") == "silver_reference_mismatch"
    ]
    body_review = sorted(
        (
            issue
            for issue in review_issues
            if issue.get("field") == "body_text"
        ),
        key=lambda issue: float(issue.get("token_f1", 1.0)),
    )[:10]
    body_review_rows = [
        (
            issue["url"],
            f"{float(issue['token_f1']):.4f}",
            f"{issue['reference_tokens']} / {issue['extracted_tokens']}",
            issue["difference_context"],
        )
        for issue in body_review
    ]
    gates_by_name = {gate.name: gate for gate in validation.gates}
    join_gate = gates_by_name["one_to_one_join"]
    join_summary = (
        "URL sets match one-to-one between the `html` and `default` configurations."
        if join_gate.status is GateStatus.PASS
        else f"URL-set contract did not pass: {join_gate.observed}."
    )
    body_outlier_count = int(body["below_0_90"])
    publication_decision = (
        (
            "The accepted document records passed the project's prespecified structural and "
            "silver-agreement thresholds. This is an automated contract result, not proof of "
            "ground-truth accuracy. "
            f"{body_outlier_count} body outliers below 0.90 token F1 await human adjudication."
        )
        if validation.status is not GateStatus.FAIL
        else (
            "The document layer is not ready for descriptive analysis because at least one "
            "automated contract gate failed. Resolve the failed gates before using its findings."
        )
    )
    reference_lag = profile["modification_lag"]
    extracted_lag = document_profile["modification_lag"]

    content = f"""# Validation report

**Decision:** {_decision(validation)}

This report evaluates the release-level document extractor on the pinned Big Local News snapshot.
It distinguishes source completeness, value validity, extractor agreement, and publication
readiness. The companion structured configuration is treated as a **silver reference**, not
infallible ground truth.

## Reproducibility

- Dataset: `{metadata.get("dataset_id", metadata.get("source", "local"))}`
- Revision: `{metadata.get("revision", "local files")}`
- Split: `{metadata.get("split", "local")}`
- Raw fingerprint: `{metadata.get("raw_fingerprint", "not available")}`
- Reference fingerprint: `{metadata.get("reference_fingerprint", "not available")}`
- Reference SHA-256: `{profile["sha256"]}`
- Input rows: {accounting["input"]:,}

## Executive result

- {accounting["accepted"]:,}/{accounting["input"]:,} rows were accepted as press releases.
- {accounting["quarantined"]:,}/{accounting["input"]:,} rows were retained in quarantine; none
  were silently deleted.
- {join_summary}
- The pipeline extracted {accounting["events"]:,} event candidates and
  {accounting["people"]:,} explicit name-and-age candidates. These are **exploratory candidates**,
  not publication-ready facts. The supplied fixed purposive QA sample and row-level candidate
  tables require independent adjudication.

## Why “populated” is not the same as “valid”

The companion `default` configuration has a non-empty `date_last_updated` value in all
{profile["rows"]:,} rows, but only {profile["valid_modified_dates"]:,} values parse as dates.
The other {profile["invalid_modified_count"]:,} values appear to be article prose mistakenly stored
in that field, consistent with substring-based extraction.
This pipeline reads `meta[property="article:modified_time"]` instead of searching body text for
the word “updated.”

{markdown_table(["Source URL", "Invalid populated value"], invalid_rows) if invalid_rows else "No invalid modified dates found."}

## Automated gates

{markdown_table(["Gate", "Status", "Observed", "Requirement", "Interpretation"], gate_rows)}

## Field-level silver-reference comparison

Coverage asks whether the DOM extractor produced a value when the reference had one. Agreement is
normalized exact match among pairs where both had values. Image and body disagreements are reviewed
as possible reference defects because the DOM may preserve material omitted by the reference.

{markdown_table(["Field", "Reference present", "Extracted present", "Paired", "Coverage", "Exact / paired", "Extra DOM values"], metric_rows)}

### Body-text similarity

- Compared: {int(body["compared"]):,}
- Normalized exact matches: {int(body["exact_matches"]):,}
  ({float(body["exact_rate"]):.2%})
- Below 0.90 token F1: {int(body["below_0_90"]):,}
- Below 0.95 token F1: {int(body["below_0_95"]):,}
- Mean token F1: {float(body["mean_token_f1"]):.4f}
- Median token F1: {float(body["median_token_f1"]):.4f}
- 5th percentile token F1: {float(body["p05_token_f1"]):.4f}
- Minimum token F1: {float(body["minimum_token_f1"]):.4f}

Exact text is intentionally not the only criterion: the raw DOM can contain headings, table rows,
captions, or cards that the silver reference omitted.

### Review queue

The pipeline wrote {len(review_issues):,} non-exact comparisons to
`tables/validation_issues.csv`; these are audit leads, not automatically classified extractor
errors. That queue includes token/character lengths, first-difference context, and blank
adjudication columns. The ten lowest body-text scores are shown below.

{markdown_table(["URL", "Token F1", "Reference / DOM tokens", "First difference"], body_review_rows) if body_review_rows else "No body-text mismatches found."}

## Quarantine

{markdown_table(["URL", "Drupal entity type", "Quality flags"], quarantine_rows) if quarantine_rows else "No rows were quarantined."}

## Reference-data audit

- Unique source URLs: {profile["unique_urls"]:,}/{profile["rows"]:,}
- Valid publication dates: {profile["valid_published_dates"]:,}/{profile["rows"]:,}
- Valid modified dates: {profile["valid_modified_dates"]:,}/{profile["rows"]:,}
- Duplicate-title groups: {len(profile["duplicate_title_groups"]):,}
- Non-US region labels in the field documented as `state`:
  {", ".join(profile["non_us_region_labels"]) or "none"}
- Companion-config valid publication/modified pairs: {reference_lag["valid_pairs"]:,}
- Companion-config pairs with equal date metadata: {reference_lag["same_day"]:,}
- Companion-config negative metadata lags: {reference_lag["negative"]:,}
- Companion-config median metadata lag: {reference_lag["median_days"]} days
- DOM-extracted valid publication/modified pairs: {extracted_lag["valid_pairs"]:,}
- DOM-extracted pairs with equal date metadata: {extracted_lag["same_day"]:,}
- DOM-extracted negative metadata lags: {extracted_lag["negative"]:,}
- DOM-extracted median metadata lag: {extracted_lag["median_days"]} days

The duplicate headline confirms that title is not a safe primary key. The international dateline
confirms that a geography model needs region and country rather than a U.S.-only state validator.
Modified metadata cannot establish whether a substantive content edit occurred because page
version history is not available.

## Publication-readiness decision

{publication_decision}

The **event/person candidate layer remains on hold for journalistic use**. The document-level QA
sheet can produce sample-descriptive micro precision/recall/F1; the row-level event and person
audit sheets are required to adjudicate provisional action, legal-stage, count, role, and relation
labels. No corpus confidence interval is reported from the purposive sample.

This is a corpus of ICE-authored public statements. It is not a census of enforcement actions, and
an ICE allegation is not an independently verified fact.
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_findings_report(
    path: Path,
    tables: dict[str, pd.DataFrame],
    validation: ValidationResult,
) -> None:
    documents = tables["documents"]
    accepted = documents[documents["parse_status"] == "accepted"]
    dated = accepted.dropna(subset=["published_date"])
    years = dated["year"].value_counts().sort_index()
    recent_count = int(years.get("2025", 0) + years.get("2026", 0))
    monthly = tables["monthly_volume"].sort_values("documents", ascending=False).head(5)
    topics = tables["topics"].head(12)
    regions = tables["dateline_regions"].head(12)
    multi_topic = int((accepted["topic_count"] > 1).sum())
    known_topic = int((accepted["topic_count"] > 0).sum())
    topic_assignments = int(accepted["topic_count"].sum())
    lag_values = accepted["modification_lag_days"].dropna().astype(int)
    quarantine_count = validation.row_accounting["quarantined"]
    input_count = validation.row_accounting["input"]
    quarantine_share = quarantine_count / input_count if input_count else 0.0
    known_regions = int(accepted["dateline_region"].notna().sum())
    raw_datelines = int(accepted["has_dateline"].sum())

    if validation.status is GateStatus.FAIL:
        failed_gates = [
            gate.name for gate in validation.gates if gate.status is GateStatus.FAIL
        ]
        content = f"""# Descriptive findings withheld

No release-level findings were generated because the automated validation result is `FAIL`.
Accepted rows: {len(accepted):,}/{validation.row_accounting["input"]:,}. Failed gates:
{", ".join(f"`{name}`" for name in failed_gates)}.

The validation report and quarantine table remain available for diagnosis. This fail-safe prevents
partial or invalid extraction output from being narrated as data.
"""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return

    recent_dates = dated[dated["year"].isin(["2025", "2026"])]["published_date"]
    recent_start = recent_dates.min() if not recent_dates.empty else "not available"
    recent_end = recent_dates.max() if not recent_dates.empty else "not available"
    recent_share = recent_count / len(dated) if len(dated) else 0.0
    multi_topic_share = multi_topic / known_topic if known_topic else 0.0

    monthly_rows = [
        (row["month"], int(row["documents"])) for row in monthly.to_dict(orient="records")
    ]
    topic_rows = [
        (
            row["topic"],
            int(row["documents"]),
            f"{float(row['share_of_documents_with_topics']):.2%}",
        )
        for row in topics.to_dict(orient="records")
    ]
    region_rows = [
        (
            row["dateline_region"],
            int(row["documents"]),
            f"{float(row['share_of_known']):.2%}",
        )
        for row in regions.to_dict(orient="records")
    ]

    content = f"""# Descriptive findings

## Scope first

These findings describe **which ICE press releases appear in this dataset and how ICE presents
them**. They do not measure all ICE activity, establish prevalence, or verify agency claims.
Publication dates are not enforcement-event dates; press-release datelines are not necessarily
event locations.

## Corpus coverage

- Accepted press releases: {len(accepted):,}
- Valid publication dates: {len(dated):,}
- 2025–2026 releases: {recent_count:,}/{len(dated):,} ({recent_share:.2%})
- Earlier releases: {len(dated) - recent_count:,}/{len(dated):,}
- Quarantined non-release pages: {quarantine_count:,}

The source is heavily concentrated in 2025–2026 and contains a multi-year gap. The observed
continuous 2025–2026 run spans {recent_start} through {recent_end}; January 2025 and May 2026 are
partial edges of that run. The dataset card does not establish a complete collection window, so
annual or edge-month comparisons require care.

![Monthly publication volume](figures/monthly_release_volume.png)

### Largest months represented in the corpus

{markdown_table(["Publication month", "Documents"], monthly_rows)}

The correct interpretation is “the dataset contains the most releases in this month,” not “ICE
conducted the most enforcement in this month.”

## Topics are multi-label

Topics were decoded from Drupal's controlled taxonomy, not split naively on commas. This matters
because labels such as `Firearms, Ammunition and Explosives` contain commas internally.

- Documents with known topics: {known_topic:,}
- Multi-topic documents: {multi_topic:,}/{known_topic:,} ({multi_topic_share:.2%})
- Document-topic assignments: {topic_assignments:,}

Percentages use {known_topic:,} documents as the denominator. Because a document can have multiple
labels, topic shares do not sum to 100%.

{markdown_table(["Topic", "Documents", "Share of documents with topics"], topic_rows)}

![Top topic labels](figures/top_topics.png)

## Datelines are communication geography

The metadata region field is populated for {known_regions:,}/{len(accepted):,} accepted releases.
The table denominator is those {known_regions:,} releases; the share is not an estimate of event
geography.

{markdown_table(["Metadata dateline region", "Documents", f"Share of populated regions (n={known_regions:,})"], region_rows)}

![Top dateline regions](figures/top_dateline_regions.png)

These are publication datelines. A Washington dateline can describe an event in Texas; using this
field as an enforcement-location measure would create a category error. The raw corpus also includes
an international dateline, so the extracted model stores city, region code/label, and country
separately. A body-level raw dateline string was detected in {raw_datelines:,}/{len(accepted):,}
accepted releases; metadata supplied the region where that body-level string was absent.

## Published/modified metadata lag

Among {len(lag_values):,} accepted documents with both dates, the extracted median modification lag
is {lag_values.median():.0f} days; {int((lag_values == 0).sum()):,} had equal published and
modified metadata dates, and {int((lag_values < 0).sum()):,} have a negative lag. Long lags are
retained for audit rather than silently clipped. These fields do not reveal whether a substantive
content edit occurred because page version history is unavailable.

## Sensitivity to quarantine

All quarantined rows are excluded from the accepted-release summaries above and remain listed in
the quarantine table. The release-signature decision affects
{quarantine_count:,}/{input_count:,}
({quarantine_share:.2%}) input rows. Missing release fields
are not imputed for those rows, so they cannot be assigned to a topic, metadata-region, or release
month without inventing data. This bounded row-accounting result is not evidence of robustness to
other extraction or classification errors.

## What still needs human validation

Rule-based event and person candidates preserve exact evidence spans. Their rules assign separate
**provisional** action and legal-stage labels such as `charged`, `convicted`, and `sentenced`, but
the accuracy of those labels and person-to-event roles has not been measured. Before reporting
about people or action counts:

1. independently label the fixed purposive QA sample;
2. use the row-level audit sheets to adjudicate action, legal stage, count, person role, and relation;
3. report sample-descriptive precision, recall, and F1 with explicit numerators/denominators;
4. design a probability sample with document clustering before claiming corpus uncertainty;
5. compare dateline geography with body-derived event geography;
6. retain qualifiers such as “about,” “at least,” and “more than.”
"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_audit_sample(
    documents: list[DocumentRecord],
    events: list[EventCandidate],
    people: list[PersonCandidate],
    *,
    size: int = 30,
    seed: int = 20260729,
) -> pd.DataFrame:
    reasons: defaultdict[str, set[str]] = defaultdict(set)
    by_id = {doc.document_id: doc for doc in documents}
    accepted = [doc for doc in documents if doc.parse_status.value == "accepted"]

    for document in documents:
        if document.parse_status.value == "quarantined":
            reasons[document.document_id].add("quarantine")
        if document.tables:
            reasons[document.document_id].add("contains_table")
    for document in sorted(
        (doc for doc in accepted if len(doc.topics) > 1),
        key=lambda doc: (-len(doc.topics), doc.document_id),
    )[:4]:
        reasons[document.document_id].add("multi_topic")
    for document in sorted(
        (
            doc
            for doc in accepted
            if any("fallback" in flag for flag in doc.quality_flags)
        ),
        key=lambda doc: doc.document_id,
    )[:3]:
        reasons[document.document_id].add("fallback")

    dated = sorted(
        (doc for doc in accepted if doc.published_date),
        key=lambda doc: str(doc.published_date),
    )
    for document in dated[:3]:
        reasons[document.document_id].add("oldest")
    for document in dated[-3:]:
        reasons[document.document_id].add("newest")
    for document in sorted(accepted, key=lambda doc: doc.word_count)[:3]:
        reasons[document.document_id].add("shortest")
    for document in sorted(accepted, key=lambda doc: doc.word_count, reverse=True)[:3]:
        reasons[document.document_id].add("longest")

    selected = set(reasons)
    randomizer = random.Random(seed)
    pool = [doc.document_id for doc in accepted if doc.document_id not in selected]
    randomizer.shuffle(pool)
    for document_id in pool:
        if len(selected) >= size:
            break
        selected.add(document_id)
        reasons[document_id].add("seeded_random")

    event_counts = Counter(candidate.document_id for candidate in events)
    people_counts = Counter(candidate.document_id for candidate in people)
    rows: list[dict[str, Any]] = []
    for document_id in sorted(selected):
        document = by_id[document_id]
        rows.append(
            {
                "document_id": document_id,
                "url": document.input_url,
                "title": document.title,
                "published_date": document.published_date,
                "topics": " | ".join(document.topics),
                "word_count": document.word_count,
                "event_candidates": event_counts[document_id],
                "person_candidates": people_counts[document_id],
                "selection_reason": " | ".join(sorted(reasons[document_id])),
                "is_press_release_gold": "",
                "event_false_positives": "",
                "event_false_negatives": "",
                "person_false_positives": "",
                "person_false_negatives": "",
                "reviewer": "",
                "reviewer_notes": "",
            }
        )
    return pd.DataFrame(rows)
