# KPI Definitions

## Total Equipment

Distinct count of `equipment_id` in the cleaned equipment table.

## Operational Equipment Rate

Operational Equipment Rate = Operational Equipment / Total Equipment

Operational equipment is defined as equipment where `operational_status` equals
`Operational`.

## Total Downtime Hours

Sum of `downtime_hours` across all cleaned failure records.

## Failure Count

Distinct count of `failure_id` in the cleaned failures table.

## Average Downtime per Failure

Average Downtime per Failure = Total Downtime Hours / Failure Count

This shows the average downtime impact of each recorded failure event.

## Maintenance Frequency

Maintenance Frequency = Maintenance Event Count / Total Equipment

This is calculated for the loaded analysis period. It should be compared across
similar date ranges.

## High Priority Equipment Count

Count of equipment classified as `High` in `equipment_priority.csv`.

Priority score uses a weighted blend:

- 40% downtime score
- 30% failure count score
- 20% abnormal sensor reading rate score
- 10% maintenance cost score

The scoring is a BI prioritization method, not a machine learning prediction.

## MTBF Days

MTBF is included only when repeated failure dates exist for the same equipment.

MTBF Days = Average days between consecutive failures for equipment with two or
more failure records.

Do not interpret MTBF for equipment with zero or one failure in the analysis
period.

## MTTR

MTTR is not included as a core KPI in this project because the dataset does not
capture both repair start and repair completion timestamps. The maintenance
table includes `maintenance_duration`, which can be analyzed as maintenance
effort, but it should not be labeled MTTR unless the business confirms that it
represents repair elapsed time.

