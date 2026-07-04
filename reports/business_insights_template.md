# Business Insights Template

Use this structure when presenting the final dashboard. Replace the placeholders
with outputs from `reports/business_insights.md` after running the analysis.

## Executive Summary

- Total equipment:
- Operational equipment rate:
- Total downtime hours:
- Failure count:
- Average downtime per failure:
- High-priority equipment count:

## Which Machines Contribute Most Downtime?

Use `reports/outputs/equipment_downtime_ranking.csv`.

Key observations:

- Machine 1:
- Machine 2:
- Machine 3:

## Which Equipment Types Fail Most Often?

Use `reports/outputs/failure_by_equipment_type.csv`.

Key observations:

- Highest failure-count equipment type:
- Highest downtime equipment type:

## Which Locations Have Operational Issues?

Use `reports/outputs/downtime_by_plant.csv`.

Key observations:

- Highest downtime plant:
- Highest average downtime per failure:

## Are Abnormal Sensor Readings Associated With Failures?

Use:

- `reports/outputs/sensor_failure_correlation.csv`
- `reports/outputs/sensor_failure_association.csv`

Interpretation:

- Compare failure-window rates for abnormal vs normal readings.
- Do not claim causation. Treat the result as an operational monitoring signal.

## Do Some Machines Fail Repeatedly After Maintenance?

Use `reports/outputs/post_maintenance_failures.csv`.

Interpretation:

- Review machines with repeated failures within 30 days after maintenance.
- Confirm maintenance scope, replaced parts, technician notes, and operating
  conditions before making conclusions.

## Which Machines Should Be Prioritized?

Use:

- `data/processed/equipment_priority.csv`
- `reports/outputs/high_priority_equipment.csv`

Prioritization logic:

- Downtime contribution
- Failure frequency
- Abnormal sensor reading rate
- Maintenance cost

