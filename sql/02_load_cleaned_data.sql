/*
Load processed CSVs into PostgreSQL.

Usage:
1. Generate raw data: python src/generate_sample_data.py
2. Clean data: python src/clean_and_validate_data.py
3. In psql from the project root:
   \i sql/01_schema.sql
   \i sql/02_load_cleaned_data.sql
*/

SET search_path = maintenance_ops;

TRUNCATE TABLE
    data_quality_summary,
    kpi_snapshot,
    monthly_operations_summary,
    equipment_priority,
    fact_sensor_readings,
    fact_maintenance,
    fact_failures,
    dim_equipment
RESTART IDENTITY CASCADE;

\copy dim_equipment(equipment_id, equipment_type, installation_date, plant_location, manufacturer, operational_status) FROM 'data/processed/equipment_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy fact_sensor_readings(sensor_reading_id, reading_timestamp, reading_date, reading_month, equipment_id, equipment_type, plant_location, temperature, vibration, pressure, rotational_speed, operating_hours, abnormal_temperature_flag, abnormal_vibration_flag, abnormal_pressure_flag, abnormal_speed_flag, abnormal_reading_flag, impossible_reading_flag) FROM 'data/processed/sensor_readings_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy fact_failures(failure_id, equipment_id, failure_date, failure_type, severity, downtime_hours, failure_month) FROM 'data/processed/failures_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy fact_maintenance(maintenance_id, equipment_id, maintenance_date, maintenance_type, maintenance_duration, maintenance_cost, technician_team, maintenance_month) FROM 'data/processed/maintenance_clean.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy equipment_priority(equipment_id, equipment_type, plant_location, operational_status, failure_count, total_downtime_hours, avg_downtime_hours, last_failure_date, sensor_reading_count, abnormal_reading_count, abnormal_reading_rate, maintenance_count, total_maintenance_cost, avg_maintenance_duration, priority_score, priority_bucket) FROM 'data/processed/equipment_priority.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy monthly_operations_summary(month, failure_count, downtime_hours, maintenance_count, maintenance_duration_hours, maintenance_cost, sensor_reading_count, abnormal_reading_count, abnormal_reading_rate) FROM 'data/processed/monthly_operations_summary.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy kpi_snapshot(kpi_name, kpi_value, kpi_definition) FROM 'data/processed/kpi_snapshot.csv' WITH (FORMAT csv, HEADER true, NULL '');

\copy data_quality_summary(table_name, check_name, issue_count, action_taken) FROM 'data/processed/data_quality_summary.csv' WITH (FORMAT csv, HEADER true, NULL '');

SELECT 'dim_equipment' AS table_name, COUNT(*) AS row_count FROM dim_equipment
UNION ALL
SELECT 'fact_sensor_readings', COUNT(*) FROM fact_sensor_readings
UNION ALL
SELECT 'fact_failures', COUNT(*) FROM fact_failures
UNION ALL
SELECT 'fact_maintenance', COUNT(*) FROM fact_maintenance
UNION ALL
SELECT 'equipment_priority', COUNT(*) FROM equipment_priority;

