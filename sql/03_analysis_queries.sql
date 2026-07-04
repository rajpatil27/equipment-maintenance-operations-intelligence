/*
Operational analytics queries.

These queries demonstrate SQL analysis with joins, CTEs, rankings, LAG(),
RANK(), and rolling/window calculations.
*/

SET search_path = maintenance_ops;

-- 1. KPI snapshot from base tables.
WITH kpis AS (
    SELECT
        COUNT(DISTINCT e.equipment_id) AS total_equipment,
        ROUND(
            COUNT(DISTINCT e.equipment_id) FILTER (WHERE e.operational_status = 'Operational')
            ::NUMERIC / NULLIF(COUNT(DISTINCT e.equipment_id), 0),
            4
        ) AS operational_equipment_rate,
        COUNT(DISTINCT f.failure_id) AS failure_count,
        COALESCE(SUM(f.downtime_hours), 0) AS total_downtime_hours,
        ROUND(
            COALESCE(SUM(f.downtime_hours), 0) / NULLIF(COUNT(DISTINCT f.failure_id), 0),
            2
        ) AS avg_downtime_per_failure,
        COUNT(DISTINCT m.maintenance_id) AS maintenance_count
    FROM dim_equipment e
    LEFT JOIN fact_failures f
        ON e.equipment_id = f.equipment_id
    LEFT JOIN fact_maintenance m
        ON e.equipment_id = m.equipment_id
)
SELECT *
FROM kpis;

-- 2. Rank equipment by total downtime using RANK().
WITH equipment_downtime AS (
    SELECT
        e.equipment_id,
        e.equipment_type,
        e.plant_location,
        COUNT(f.failure_id) AS failure_count,
        COALESCE(SUM(f.downtime_hours), 0) AS total_downtime_hours
    FROM dim_equipment e
    LEFT JOIN fact_failures f
        ON e.equipment_id = f.equipment_id
    GROUP BY e.equipment_id, e.equipment_type, e.plant_location
)
SELECT
    *,
    RANK() OVER (ORDER BY total_downtime_hours DESC) AS downtime_rank
FROM equipment_downtime
ORDER BY downtime_rank, equipment_id;

-- 3. Frequently failing equipment.
SELECT
    e.equipment_id,
    e.equipment_type,
    e.plant_location,
    COUNT(f.failure_id) AS failure_count,
    SUM(f.downtime_hours) AS total_downtime_hours,
    ROUND(AVG(f.downtime_hours), 2) AS avg_downtime_hours
FROM fact_failures f
JOIN dim_equipment e
    ON f.equipment_id = e.equipment_id
GROUP BY e.equipment_id, e.equipment_type, e.plant_location
HAVING COUNT(f.failure_id) >= 2
ORDER BY failure_count DESC, total_downtime_hours DESC;

-- 4. Downtime by plant location.
SELECT
    e.plant_location,
    COUNT(f.failure_id) AS failure_count,
    SUM(f.downtime_hours) AS total_downtime_hours,
    ROUND(AVG(f.downtime_hours), 2) AS avg_downtime_per_failure
FROM fact_failures f
JOIN dim_equipment e
    ON f.equipment_id = e.equipment_id
GROUP BY e.plant_location
ORDER BY total_downtime_hours DESC;

-- 5. Failure type frequency and downtime contribution.
WITH failure_type_summary AS (
    SELECT
        failure_type,
        COUNT(*) AS failure_count,
        SUM(downtime_hours) AS total_downtime_hours
    FROM fact_failures
    GROUP BY failure_type
)
SELECT
    failure_type,
    failure_count,
    total_downtime_hours,
    ROUND(
        total_downtime_hours / NULLIF(SUM(total_downtime_hours) OVER (), 0),
        4
    ) AS downtime_contribution_pct
FROM failure_type_summary
ORDER BY failure_count DESC, total_downtime_hours DESC;

-- 6. Average downtime per failure by severity.
SELECT
    severity,
    COUNT(*) AS failure_count,
    ROUND(AVG(downtime_hours), 2) AS avg_downtime_hours,
    MIN(downtime_hours) AS min_downtime_hours,
    MAX(downtime_hours) AS max_downtime_hours
FROM fact_failures
GROUP BY severity
ORDER BY avg_downtime_hours DESC;

-- 7. Repeated failures with LAG().
WITH ordered_failures AS (
    SELECT
        f.*,
        LAG(f.failure_date) OVER (
            PARTITION BY f.equipment_id
            ORDER BY f.failure_date
        ) AS previous_failure_date,
        LAG(f.failure_type) OVER (
            PARTITION BY f.equipment_id
            ORDER BY f.failure_date
        ) AS previous_failure_type
    FROM fact_failures f
)
SELECT
    equipment_id,
    failure_id,
    failure_date,
    failure_type,
    previous_failure_date,
    previous_failure_type,
    failure_date - previous_failure_date AS days_since_previous_failure,
    downtime_hours
FROM ordered_failures
WHERE previous_failure_date IS NOT NULL
ORDER BY days_since_previous_failure, equipment_id;

-- 8. Monthly current vs previous failure and downtime periods.
WITH monthly AS (
    SELECT
        failure_month,
        COUNT(*) AS failure_count,
        SUM(downtime_hours) AS downtime_hours
    FROM fact_failures
    GROUP BY failure_month
),
with_previous AS (
    SELECT
        failure_month,
        failure_count,
        downtime_hours,
        LAG(failure_count) OVER (ORDER BY failure_month) AS previous_failure_count,
        LAG(downtime_hours) OVER (ORDER BY failure_month) AS previous_downtime_hours
    FROM monthly
)
SELECT
    failure_month,
    failure_count,
    previous_failure_count,
    failure_count - COALESCE(previous_failure_count, 0) AS failure_count_change,
    downtime_hours,
    previous_downtime_hours,
    downtime_hours - COALESCE(previous_downtime_hours, 0) AS downtime_change_hours
FROM with_previous
ORDER BY failure_month;

-- 9. Rolling 3-month downtime using SUM() OVER().
SELECT
    month,
    failure_count,
    downtime_hours,
    SUM(downtime_hours) OVER (
        ORDER BY month
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ) AS rolling_3_month_downtime_hours
FROM monthly_operations_summary
ORDER BY month;

-- 10. Maintenance frequency by equipment and type.
WITH maintenance_counts AS (
    SELECT
        m.equipment_id,
        e.equipment_type,
        m.maintenance_type,
        COUNT(*) AS maintenance_count,
        SUM(m.maintenance_duration) AS maintenance_duration_hours,
        SUM(m.maintenance_cost) AS maintenance_cost
    FROM fact_maintenance m
    JOIN dim_equipment e
        ON m.equipment_id = e.equipment_id
    GROUP BY m.equipment_id, e.equipment_type, m.maintenance_type
)
SELECT
    *,
    RANK() OVER (
        PARTITION BY maintenance_type
        ORDER BY maintenance_count DESC, maintenance_cost DESC
    ) AS maintenance_frequency_rank
FROM maintenance_counts
ORDER BY maintenance_type, maintenance_frequency_rank;

-- 11. Abnormal sensor readings followed by a failure within 7 days.
WITH sensor_failure_window AS (
    SELECT
        s.sensor_reading_id,
        s.equipment_id,
        s.reading_timestamp,
        s.abnormal_reading_flag,
        EXISTS (
            SELECT 1
            FROM fact_failures f
            WHERE f.equipment_id = s.equipment_id
              AND f.failure_date BETWEEN s.reading_date AND s.reading_date + INTERVAL '7 days'
        ) AS failure_next_7_days
    FROM fact_sensor_readings s
)
SELECT
    abnormal_reading_flag,
    COUNT(*) AS reading_count,
    COUNT(*) FILTER (WHERE failure_next_7_days) AS readings_before_failure,
    ROUND(
        COUNT(*) FILTER (WHERE failure_next_7_days)::NUMERIC / NULLIF(COUNT(*), 0),
        4
    ) AS failure_next_7_days_rate
FROM sensor_failure_window
GROUP BY abnormal_reading_flag
ORDER BY abnormal_reading_flag DESC;

-- 12. MTBF in days for equipment with repeated failures.
WITH failure_intervals AS (
    SELECT
        equipment_id,
        failure_date,
        LAG(failure_date) OVER (
            PARTITION BY equipment_id
            ORDER BY failure_date
        ) AS previous_failure_date
    FROM fact_failures
)
SELECT
    equipment_id,
    ROUND(AVG(failure_date - previous_failure_date), 1) AS mtbf_days,
    COUNT(*) AS interval_count
FROM failure_intervals
WHERE previous_failure_date IS NOT NULL
GROUP BY equipment_id
ORDER BY mtbf_days;

-- 13. High-priority equipment count.
SELECT
    priority_bucket,
    COUNT(*) AS equipment_count,
    ROUND(AVG(priority_score), 3) AS avg_priority_score
FROM equipment_priority
GROUP BY priority_bucket
ORDER BY
    CASE priority_bucket
        WHEN 'High' THEN 1
        WHEN 'Medium' THEN 2
        ELSE 3
    END;

