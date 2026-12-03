# Phase 1 - Research and Problem Analysis

## Objective

Create a verified baseline for PAIMANA-AI before implementation. This document records what can be confirmed publicly and separates it from proposed enhancements.

## Public-source review status

- Official reference: https://ipm.mospi.gov.in/
- Open-data reference: https://www.data.gov.in/
- On 2026-12-02, the official PAIMANA host could not be resolved by the current environment. The open-data portal returned an HTTP 200 response but blocked automated content extraction.
- Because the public pages could not be retrieved reliably, this project does **not** make unsupported claims about features, data quality, or limitations of the existing PAIMANA platform.
- Dataset discovery and license review must be completed against downloadable public files before ML training.

## Dataset policy

No government dataset is assumed to be real until its source, schema, publisher, date, and usage terms are verified.

If a verified public dataset is unavailable or unsuitable:

1. Generate and clearly label a synthetic demonstration dataset.
2. State that the data is synthetic in the UI and documentation.
3. Do not use synthetic rows to claim real-world ML performance.
4. Keep raw, processed, and synthetic data in separate versioned directories.

## Proposed data entities

- Projects
- Project financial snapshots
- Progress snapshots
- Milestones
- Risk assessments
- Predictions
- Alerts
- Recommendations
- Users and roles
- Audit events

## Differentiating capabilities

PAIMANA-AI is designed to add explainable, evidence-based decision support to ordinary project monitoring:

- Configurable dynamic project risk index
- Cost and schedule prediction with separate reported metrics
- SHAP or equivalent factor explanations
- Early-warning rules and acknowledgement workflow
- Isolation-based anomaly review
- What-if simulation clearly identified as hypothetical
- Database-grounded AI assistant responses
- Data-quality scoring and missing-value visibility
- Audit trail for changes and decisions

## Out-of-scope claims

The application will not claim that its results are:

- Official government forecasts
- Approved risk scores
- Fraud determinations
- Independent engineering or financial advice

