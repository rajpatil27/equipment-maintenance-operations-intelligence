# Project Workflow

Raw Data -> Python Cleaning & EDA -> PostgreSQL Database -> SQL Analysis ->
Power BI Dashboard -> Business Insights

## 1. Raw Data

The project starts with four operational CSV files:

- `equipment.csv`
- `sensor_readings.csv`
- `failures.csv`
- `maintenance.csv`

If real data is unavailable, run `src/generate_sample_data.py` to create a
realistic synthetic dataset.

## 2. Python Cleaning and Validation

Run `src/clean_and_validate_data.py` to:

- Check missing values
- Remove duplicates
- Fix dates and numeric data types
- Validate equipment IDs across tables
- Detect impossible sensor readings
- Keep meaningful extreme readings and flag them as abnormal
- Create processed dashboard-ready tables

## 3. Python EDA

Run `src/eda_analysis.py` to generate:

- Summary statistics
- Failure frequency analysis
- Downtime distribution analysis
- Maintenance trend analysis
- Sensor/failure association outputs
- Business insights report based on generated analysis output

## 4. PostgreSQL

Use the SQL scripts to create the schema, load cleaned data, and run operational
analysis queries using joins, CTEs, rankings, and window functions.

## 5. Power BI

Import processed CSVs or connect to PostgreSQL. Build the three-page dashboard:

- Operations Overview
- Equipment Health Analysis
- Maintenance & Failure Analysis

## 6. Business Insights

Use `reports/business_insights.md` as the generated insight report. It should be
refreshed whenever the underlying data changes.

