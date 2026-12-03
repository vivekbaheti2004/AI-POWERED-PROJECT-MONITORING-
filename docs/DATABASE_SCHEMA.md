# Database Schema Outline

## users

- id UUID primary key
- email unique not null
- hashed_password not null
- full_name
- role_id foreign key
- is_active
- timestamps

## roles

- id UUID primary key
- name unique: Administrator, Project Manager, Decision Maker
- permissions JSON or normalized permission table

## projects

- id UUID primary key
- external_project_code unique
- name
- sector
- state
- district
- original_cost
- revised_cost
- planned_start
- planned_end
- actual_start
- actual_end
- status
- timestamps

## project_financials

- id UUID primary key
- project_id foreign key
- snapshot_date
- total_expenditure
- committed_expenditure
- revised_cost

## project_milestones

- id UUID primary key
- project_id foreign key
- name
- planned_date
- actual_date
- status
- weight

## project_progress

- id UUID primary key
- project_id foreign key
- snapshot_date
- planned_progress
- actual_progress
- issues_summary

## risk_assessments

- id UUID primary key
- project_id foreign key
- assessment_date
- risk_score
- risk_level
- component_scores JSON
- data_quality_score
- model_version

## predictions

- id UUID primary key
- project_id foreign key
- prediction_type
- prediction_date
- predicted_value
- probability
- model_version
- input_snapshot JSON

## alerts

- id UUID primary key
- project_id foreign key
- category
- severity
- explanation
- recommended_action
- status
- created_at
- acknowledged_at
- resolved_at

## recommendations

- id UUID primary key
- alert_id or project_id foreign key
- title
- description
- status

## audit_logs

- id UUID primary key
- actor_user_id foreign key
- action
- resource_type
- resource_id
- old_value JSON
- new_value JSON
- ip_address
- timestamp
