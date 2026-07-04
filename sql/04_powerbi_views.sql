/*
Power BI helper views.

These views keep the Power BI model simple while preserving the normalized fact
and dimension tables for SQL analysis.
*/

SET search_path = maintenance_ops;

CREATE OR REPLACE VIEW v_operations_overview AS
SELECT
    m.month,
    m.failure_count,
    m.downtime_hours,
    m.maintenance_count,
    m.maintenance_duration_hours,
    m.maintenance_cost,
    m.sensor_reading_count,
    m.abnormal_reading_count,
    m.abnormal_reading_rate,
    SUM(m.downtime_hours) OVER (ORDER BY m.month) AS cumulative_downtime_hours
FROM monthly_operations_summary m;

CREATE OR REPLACE VIEW v_equipment_failure_summary AS
SELECT
    e.equipment_id,
    e.equipment_type,
    e.plant_location,
    e.manufacturer,
    e.operational_status,
    COUNT(f.failure_id) AS failure_count,
    COALESCE(SUM(f.downtime_hours), 0) AS total_downtime_hours,
    ROUND(COALESCE(AVG(f.downtime_hours), 0), 2) AS avg_downtime_hours,
    MAX(f.failure_date) AS last_failure_date
FROM dim_equipment e
LEFT JOIN fact_failures f
    ON e.equipment_id = f.equipment_id
GROUP BY
    e.equipment_id,
    e.equipment_type,
    e.plant_location,
    e.manufacturer,
    e.operational_status;

CREATE OR REPLACE VIEW v_equipment_health_daily AS
SELECT
    s.reading_date,
    s.equipment_id,
    s.equipment_type,
    s.plant_location,
    ROUND(AVG(s.temperature), 2) AS avg_temperature,
    ROUND(AVG(s.vibration), 3) AS avg_vibration,
    ROUND(AVG(s.pressure), 2) AS avg_pressure,
    ROUND(AVG(s.rotational_speed), 2) AS avg_rotational_speed,
    MAX(s.operating_hours) AS operating_hours,
    COUNT(*) AS reading_count,
    COUNT(*) FILTER (WHERE s.abnormal_reading_flag) AS abnormal_reading_count,
    BOOL_OR(s.abnormal_reading_flag) AS had_abnormal_reading
FROM fact_sensor_readings s
GROUP BY
    s.reading_date,
    s.equipment_id,
    s.equipment_type,
    s.plant_location;

CREATE OR REPLACE VIEW v_maintenance_failure_analysis AS
WITH latest_maintenance_before_failure AS (
    SELECT
        f.failure_id,
        f.equipment_id,
        f.failure_date,
        MAX(m.maintenance_date) AS last_maintenance_date
    FROM fact_failures f
    LEFT JOIN fact_maintenance m
        ON f.equipment_id = m.equipment_id
       AND m.maintenance_date <= f.failure_date
    GROUP BY f.failure_id, f.equipment_id, f.failure_date
)
SELECT
    f.failure_id,
    f.equipment_id,
    e.equipment_type,
    e.plant_location,
    f.failure_date,
    f.failure_type,
    f.severity,
    f.downtime_hours,
    lm.last_maintenance_date,
    f.failure_date - lm.last_maintenance_date AS days_since_last_maintenance
FROM fact_failures f
JOIN dim_equipment e
    ON f.equipment_id = e.equipment_id
LEFT JOIN latest_maintenance_before_failure lm
    ON f.failure_id = lm.failure_id;

