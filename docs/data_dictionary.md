# Data Dictionary

## equipment.csv

| Field | Description |
| --- | --- |
| equipment_id | Unique equipment identifier |
| equipment_type | Type of industrial asset |
| installation_date | Date the equipment was installed |
| plant_location | Plant or site where the equipment operates |
| manufacturer | Equipment manufacturer |
| operational_status | Current operating status |

## sensor_readings.csv

| Field | Description |
| --- | --- |
| timestamp | Sensor reading timestamp |
| equipment_id | Equipment associated with the reading |
| temperature | Temperature reading |
| vibration | Vibration reading |
| pressure | Pressure reading |
| rotational_speed | Rotational speed reading |
| operating_hours | Cumulative operating hours |

Cleaned sensor data also includes abnormal reading flags and impossible reading
flags for dashboard analysis.

## failures.csv

| Field | Description |
| --- | --- |
| failure_id | Unique failure identifier |
| equipment_id | Equipment that failed |
| failure_date | Date of the failure event |
| failure_type | Failure category |
| severity | Failure severity |
| downtime_hours | Downtime caused by the failure |

## maintenance.csv

| Field | Description |
| --- | --- |
| maintenance_id | Unique maintenance identifier |
| equipment_id | Equipment receiving maintenance |
| maintenance_date | Date of the maintenance activity |
| maintenance_type | Preventive, corrective, inspection, or emergency |
| maintenance_duration | Maintenance activity duration in hours |
| maintenance_cost | Maintenance cost |
| technician_team | Technician team assigned |

## Processed Outputs

| File | Purpose |
| --- | --- |
| equipment_clean.csv | Cleaned equipment dimension |
| sensor_readings_clean.csv | Cleaned and flagged sensor readings |
| failures_clean.csv | Cleaned failure fact table |
| maintenance_clean.csv | Cleaned maintenance fact table |
| equipment_priority.csv | Equipment-level risk/prioritization table |
| monthly_operations_summary.csv | Monthly failure, downtime, maintenance, and sensor summary |
| kpi_snapshot.csv | KPI definitions and current values |
| data_quality_summary.csv | Data cleaning and validation checks |

