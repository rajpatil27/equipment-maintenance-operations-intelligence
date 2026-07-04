# Power BI Dashboard Design

The dashboard is designed for plant operations, reliability, and maintenance
leaders. It focuses on operational monitoring and prioritization, not machine
learning.

## Data Model

Recommended tables:

- `dim_equipment`
- `fact_sensor_readings`
- `fact_failures`
- `fact_maintenance`
- `equipment_priority`
- `monthly_operations_summary`
- `kpi_snapshot`

Relationships:

- `dim_equipment[equipment_id]` to `fact_sensor_readings[equipment_id]`
- `dim_equipment[equipment_id]` to `fact_failures[equipment_id]`
- `dim_equipment[equipment_id]` to `fact_maintenance[equipment_id]`
- `dim_equipment[equipment_id]` to `equipment_priority[equipment_id]`

Recommended slicers:

- Plant location
- Equipment type
- Equipment ID
- Failure type
- Severity
- Maintenance type
- Month/date

## Page 1: Operations Overview

Purpose: give leaders a fast view of fleet health and downtime.

Visuals:

- KPI cards: Total Equipment, Total Failures, Total Downtime, Average Downtime
  per Failure, Operational Equipment Rate, High Priority Equipment Count
- Column chart: Downtime by Plant Location
- Line chart: Failure Trend Over Time by month
- Donut or bar chart: Equipment Status Breakdown
- Matrix: Equipment Type by Failure Count and Downtime

Suggested interactions:

- Selecting a plant filters trend, equipment status, and equipment type visuals.
- Selecting a month filters failures and maintenance activity for that period.

## Page 2: Equipment Health Analysis

Purpose: monitor sensor behavior and identify abnormal operating conditions.

Visuals:

- Line chart: Temperature, Vibration, and Pressure trends by equipment
- Scatter plot: Vibration vs Temperature, sized by Downtime Hours
- Bar chart: Abnormal Reading Count by Equipment Type
- Heatmap/matrix: Equipment ID by Month with Abnormal Reading Rate
- Table: equipment health metrics with abnormal flags

Drill-through idea:

- Drill from an equipment ID into an individual equipment page with daily sensor
  trend lines, failure history, maintenance history, and priority score.

Notes:

- Meaningful extreme readings should be flagged, not removed. This helps
  operations teams inspect conditions that may precede failures.

## Page 3: Maintenance & Failure Analysis

Purpose: connect maintenance activity with failures and downtime.

Visuals:

- Bar chart: Failure Type Frequency
- Pareto-style bar/line visual: Failure Type by Downtime Contribution %
- Matrix: Recurring Failures by Equipment
- Line/column chart: Monthly Maintenance Count and Duration
- Table: High Priority Equipment List with downtime, failures, abnormal reading
  rate, maintenance count, and priority score

Suggested conditional formatting:

- Priority bucket: High in red, Medium in amber, Low in neutral
- Abnormal reading rate: darker color for higher rates
- Downtime contribution: highlight top contributors

