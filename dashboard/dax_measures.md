# DAX Measures

Use these measures after importing the cleaned tables or connecting Power BI to
the PostgreSQL schema.

```DAX
Total Downtime =
SUM ( fact_failures[downtime_hours] )
```

```DAX
Failure Count =
DISTINCTCOUNT ( fact_failures[failure_id] )
```

```DAX
Average Downtime per Failure =
DIVIDE ( [Total Downtime], [Failure Count] )
```

```DAX
Maintenance Count =
DISTINCTCOUNT ( fact_maintenance[maintenance_id] )
```

```DAX
Total Equipment =
DISTINCTCOUNT ( dim_equipment[equipment_id] )
```

```DAX
Operational Equipment =
CALCULATE (
    DISTINCTCOUNT ( dim_equipment[equipment_id] ),
    dim_equipment[operational_status] = "Operational"
)
```

```DAX
Operational Equipment Rate =
DIVIDE ( [Operational Equipment], [Total Equipment] )
```

```DAX
High Priority Equipment Count =
CALCULATE (
    DISTINCTCOUNT ( equipment_priority[equipment_id] ),
    equipment_priority[priority_bucket] = "High"
)
```

```DAX
Downtime Contribution % =
DIVIDE (
    [Total Downtime],
    CALCULATE ( [Total Downtime], ALL ( dim_equipment ) )
)
```

```DAX
Observed Operating Hours =
SUMX (
    SUMMARIZE (
        fact_sensor_readings,
        fact_sensor_readings[equipment_id],
        "ObservedHours",
            MAX ( fact_sensor_readings[operating_hours] )
                - MIN ( fact_sensor_readings[operating_hours] )
    ),
    [ObservedHours]
)
```

```DAX
Failure Rate per 1,000 Operating Hours =
DIVIDE ( [Failure Count], [Observed Operating Hours] ) * 1000
```

## Measure Notes

- Failure Rate is defined as failures per 1,000 observed operating hours in the
  loaded analysis period.
- MTBF is calculated in SQL/Python only when equipment has at least two failure
  records. It is not a universal KPI for assets with zero or one failure.
- MTTR is not included as a core KPI because the dataset does not include an
  explicit repair start and repair completion timestamp. Maintenance duration
  can be analyzed separately, but it should not be labeled MTTR without that
  repair-time definition.

