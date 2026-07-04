# Power BI Build Notes

## Import Option

For a simple portfolio build, import the CSV files from `data/processed`:

- `equipment_clean.csv`
- `sensor_readings_clean.csv`
- `failures_clean.csv`
- `maintenance_clean.csv`
- `equipment_priority.csv`
- `monthly_operations_summary.csv`
- `kpi_snapshot.csv`

## PostgreSQL Option

For a database-backed build:

1. Run `sql/01_schema.sql`.
2. Run `sql/02_load_cleaned_data.sql`.
3. Optionally run `sql/04_powerbi_views.sql`.
4. Connect Power BI to PostgreSQL and import the base tables or helper views.

## Recommended Model Settings

- Set date fields to Date or Date/Time.
- Set cost and downtime fields to decimal number.
- Format rate measures as percentages.
- Hide technical columns such as `sensor_reading_id` if they are not used in
  visuals.
- Keep `equipment_priority` visible for the high-priority table.

## Dashboard Refresh

When data changes:

1. Replace raw CSV files in `data/raw`.
2. Run `python src/clean_and_validate_data.py`.
3. Run `python src/eda_analysis.py`.
4. Refresh Power BI.

