/*
Equipment Maintenance & Operations Intelligence
PostgreSQL schema for cleaned BI-ready data.

Run from the project root after generating and cleaning the CSV files.
*/

DROP SCHEMA IF EXISTS maintenance_ops CASCADE;
CREATE SCHEMA maintenance_ops;
SET search_path = maintenance_ops;

CREATE TABLE dim_equipment (
    equipment_id VARCHAR(20) PRIMARY KEY,
    equipment_type VARCHAR(80) NOT NULL,
    installation_date DATE,
    plant_location VARCHAR(80) NOT NULL,
    manufacturer VARCHAR(120),
    operational_status VARCHAR(40) NOT NULL
);

CREATE TABLE fact_failures (
    failure_id VARCHAR(30) PRIMARY KEY,
    equipment_id VARCHAR(20) NOT NULL REFERENCES dim_equipment(equipment_id),
    failure_date DATE NOT NULL,
    failure_type VARCHAR(100) NOT NULL,
    severity VARCHAR(40) NOT NULL,
    downtime_hours NUMERIC(10, 2) NOT NULL,
    failure_month CHAR(7) NOT NULL
);

CREATE TABLE fact_maintenance (
    maintenance_id VARCHAR(30) PRIMARY KEY,
    equipment_id VARCHAR(20) NOT NULL REFERENCES dim_equipment(equipment_id),
    maintenance_date DATE NOT NULL,
    maintenance_type VARCHAR(60) NOT NULL,
    maintenance_duration NUMERIC(10, 2) NOT NULL,
    maintenance_cost NUMERIC(12, 2) NOT NULL,
    technician_team VARCHAR(80),
    maintenance_month CHAR(7) NOT NULL
);

CREATE TABLE fact_sensor_readings (
    sensor_reading_id BIGINT PRIMARY KEY,
    reading_timestamp TIMESTAMP NOT NULL,
    reading_date DATE NOT NULL,
    reading_month CHAR(7) NOT NULL,
    equipment_id VARCHAR(20) NOT NULL REFERENCES dim_equipment(equipment_id),
    equipment_type VARCHAR(80) NOT NULL,
    plant_location VARCHAR(80) NOT NULL,
    temperature NUMERIC(10, 2),
    vibration NUMERIC(10, 3),
    pressure NUMERIC(10, 2),
    rotational_speed NUMERIC(10, 2),
    operating_hours NUMERIC(12, 2),
    abnormal_temperature_flag BOOLEAN NOT NULL,
    abnormal_vibration_flag BOOLEAN NOT NULL,
    abnormal_pressure_flag BOOLEAN NOT NULL,
    abnormal_speed_flag BOOLEAN NOT NULL,
    abnormal_reading_flag BOOLEAN NOT NULL,
    impossible_reading_flag BOOLEAN NOT NULL
);

CREATE TABLE equipment_priority (
    equipment_id VARCHAR(20) PRIMARY KEY REFERENCES dim_equipment(equipment_id),
    equipment_type VARCHAR(80) NOT NULL,
    plant_location VARCHAR(80) NOT NULL,
    operational_status VARCHAR(40) NOT NULL,
    failure_count INTEGER NOT NULL,
    total_downtime_hours NUMERIC(10, 2) NOT NULL,
    avg_downtime_hours NUMERIC(10, 2) NOT NULL,
    last_failure_date DATE,
    sensor_reading_count INTEGER NOT NULL,
    abnormal_reading_count INTEGER NOT NULL,
    abnormal_reading_rate NUMERIC(10, 6) NOT NULL,
    maintenance_count INTEGER NOT NULL,
    total_maintenance_cost NUMERIC(12, 2) NOT NULL,
    avg_maintenance_duration NUMERIC(10, 2) NOT NULL,
    priority_score NUMERIC(10, 3) NOT NULL,
    priority_bucket VARCHAR(20) NOT NULL
);

CREATE TABLE monthly_operations_summary (
    month CHAR(7) PRIMARY KEY,
    failure_count INTEGER NOT NULL,
    downtime_hours NUMERIC(10, 2) NOT NULL,
    maintenance_count INTEGER NOT NULL,
    maintenance_duration_hours NUMERIC(10, 2) NOT NULL,
    maintenance_cost NUMERIC(12, 2) NOT NULL,
    sensor_reading_count INTEGER NOT NULL,
    abnormal_reading_count INTEGER NOT NULL,
    abnormal_reading_rate NUMERIC(10, 6) NOT NULL
);

CREATE TABLE kpi_snapshot (
    kpi_name VARCHAR(120) PRIMARY KEY,
    kpi_value NUMERIC(14, 4),
    kpi_definition TEXT NOT NULL
);

CREATE TABLE data_quality_summary (
    table_name VARCHAR(80) NOT NULL,
    check_name VARCHAR(120) NOT NULL,
    issue_count INTEGER NOT NULL,
    action_taken TEXT NOT NULL
);

CREATE INDEX idx_failures_equipment_date
    ON fact_failures(equipment_id, failure_date);

CREATE INDEX idx_maintenance_equipment_date
    ON fact_maintenance(equipment_id, maintenance_date);

CREATE INDEX idx_sensor_equipment_timestamp
    ON fact_sensor_readings(equipment_id, reading_timestamp);

CREATE INDEX idx_sensor_month
    ON fact_sensor_readings(reading_month);

