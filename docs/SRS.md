# Software Requirements Specification

## 1. Product goal

PAIMANA-AI is an integrated project-monitoring and decision-support platform for infrastructure projects. It combines project records, financial and physical progress data, predictive models, explainable risk indicators, early warnings, scenario analysis, reports, and a database-grounded AI assistant.

## 2. Functional requirements

### Authentication and authorization

- Authenticate users with hashed passwords and JWT access tokens.
- Support Administrator, Project Manager, and Decision Maker roles.
- Enforce permissions in backend routes, not only in React components.
- Record security-sensitive actions in the audit log.

### Project management

- Create and update project details.
- Record planned and actual dates, cost, and progress.
- Maintain milestone and progress history.
- Filter projects by sector, state, status, and risk level.

### Analytics and intelligence

- Calculate a transparent risk index from 0 to 100.
- Predict final cost and estimated cost overrun.
- Estimate delay probability and remaining duration.
- Classify Low, Moderate, High, and Critical risk.
- Explain model output with factor contributions.
- Detect duplicate records, missing fields, date inconsistencies, and statistical anomalies.
- Generate evidence-linked early-warning alerts.
- Run what-if scenarios without persisting them as actual forecasts.

### Reports

- Export PDF, Excel, and CSV project reports.
- Include project overview, financial information, progress, milestones, risk, predictions, alerts, and recommendations.

### AI assistant

- Answer questions only with controlled database retrieval and calculations.
- Cite underlying project IDs and records.
- Enforce the same role permissions as the REST API.
- Never return an API key or system secret.

## 3. Risk index

The configurable initial formula uses four categories:

| Component | Maximum points |
| --- | ---: |
| Financial risk | 30 |
| Schedule risk | 30 |
| Milestone risk | 20 |
| Implementation risk | 20 |

Each component is normalized to its maximum, with the final score capped at 100. Data-quality risk is displayed separately and may reduce confidence; it is not silently mixed into project outcomes.

Initial labels:

- 0-34 Low
- 35-54 Moderate
- 55-74 High
- 75-100 Critical

## 4. Non-functional requirements

- Responsive React UI
- REST API documentation
- PostgreSQL persistence
- Input validation and structured error responses
- Environment-only secrets
- Docker deployment
- Unit, API, database, frontend, integration, and ML tests
- Correlation-free model evaluation with leakage prevention

## 5. Data and ML rules

- Store prediction-date features only.
- Exclude future outcomes, final expenditure, and final progress from prediction inputs.
- Report measured metrics with dataset and split details.
- Never fabricate model accuracy.
- Label synthetic data.
- Test anomaly findings as review candidates, not fraud conclusions.

