# Equipment Maintenance & Operations Intelligence

SQL | Python | Pandas | Power BI | Statistics

## Problem Statement

Industrial equipment downtime can reduce throughput, increase maintenance cost,
and create operational risk. Plant leaders need a clear way to monitor equipment
health, understand failure patterns, and prioritize maintenance follow-up using
operational data.

## Objective

Build an analytics and BI project that analyzes equipment, sensor, failure, and
maintenance data to identify downtime trends, failure patterns, abnormal
operating conditions, and maintenance priorities.

This is a Data Analyst / BI Analyst project. It focuses on data cleaning, SQL
analysis, KPI design, dashboard planning, and business insight generation. It is
not a heavy machine learning project.

## Business Questions

- Which machines contribute the most downtime?
- Which equipment types fail most often?
- Which plant locations show higher operational downtime?
- Are abnormal sensor readings associated with nearby failures?
- Do some machines fail repeatedly after maintenance?
- Which machines should be prioritized for investigation?

## Dataset Description

The project uses four operational datasets:

- `equipment.csv`: equipment master data, type, location, manufacturer, status
- `sensor_readings.csv`: temperature, vibration, pressure, speed, operating hours
- `failures.csv`: failure events, failure type, severity, downtime
- `maintenance.csv`: maintenance events, duration, cost, technician team

If no real data is available, `src/generate_sample_data.py` creates realistic
sample data with intentional data-quality issues for cleaning practice.

## Tools Used

- Python
- Pandas
- NumPy
- PostgreSQL
- SQL
- Power BI
- DAX
- Jupyter Notebook

## Workflow

Raw Data -> Python Cleaning & EDA -> PostgreSQL Database -> SQL Analysis ->
Power BI Dashboard -> Business Insights

## Folder Structure

```text
equipment_maintenance_operations_intelligence/
├── data/
│   ├── raw/
│   └── processed/
├── notebooks/
├── sql/
├── dashboard/
├── reports/
├── src/
├── docs/
├── README.md
└── requirements.txt
```

## Python Analysis Summary

The Python workflow performs:

- Loading raw equipment, sensor, failure, and maintenance data
- Missing-value checks
- Duplicate checks and removal
- Date and numeric data type fixes
- Equipment ID validation across all tables
- Impossible sensor reading detection
- Abnormal reading flag creation
- Summary statistics
- Sensor correlation and failure-window analysis
- Downtime distribution analysis
- Failure frequency analysis
- Maintenance trend analysis
- Equipment priority scoring

Important cleaning decision: meaningful extreme sensor readings are retained and
flagged as abnormal instead of being blindly deleted as outliers.

## SQL Analysis Summary

The SQL scripts include:

- Database schema creation
- Fact and dimension tables
- CSV loading scripts
- Joins across equipment, sensor, failure, and maintenance data
- Equipment downtime ranking
- Frequently failing equipment analysis
- Downtime by plant location
- Failure type frequency
- Average downtime per failure
- Repeated failure analysis with `LAG()`
- Monthly current vs previous downtime comparison
- Rolling downtime calculations with `SUM() OVER()`
- MTBF calculation when repeated failures exist

## Dashboard Pages

### Page 1: Operations Overview

- Total equipment
- Total failures
- Total downtime
- Average downtime per failure
- Downtime by plant
- Failure trend over time
- Equipment status breakdown

### Page 2: Equipment Health Analysis

- Sensor trends
- Temperature, vibration, and pressure patterns
- Machine-level comparison
- Equipment type performance
- Abnormal reading indicators
- Drill-through idea for individual equipment

### Page 3: Maintenance & Failure Analysis

- Failure types
- Downtime contribution
- Recurring failures
- Maintenance frequency
- Maintenance duration
- High-priority equipment list

## KPIs

- Total Equipment
- Operational Equipment Rate
- Total Downtime Hours
- Failure Count
- Average Downtime per Failure
- Maintenance Frequency
- High Priority Equipment Count
- MTBF Days, only for equipment with repeated failure records

MTTR is not included as a core KPI because the dataset does not include both
repair start and repair completion timestamps. Maintenance duration is analyzed
separately.

Full KPI definitions are available in `docs/kpi_definitions.md`.

## Key Insights Section

Do not hard-code conclusions before analysis. Run the pipeline and use:

- `reports/eda_summary.md`
- `reports/business_insights.md`
- `reports/outputs/*.csv`

The generated business insights report answers:

- which machines contribute most downtime
- which equipment types fail most often
- which locations have operational issues
- whether abnormal sensor readings are associated with failures
- whether machines fail repeatedly after maintenance
- which machines should be prioritized for investigation

## How to Run the Project

Create and activate a Python environment, then install dependencies:

```bash
pip install -r requirements.txt
```

Generate sample raw data:

```bash
python src/generate_sample_data.py
```

Clean and validate data:

```bash
python src/clean_and_validate_data.py
```

Run EDA and generate reports:

```bash
python src/eda_analysis.py
```

Load PostgreSQL tables from the project root:

```bash
psql -d your_database_name
\i sql/01_schema.sql
\i sql/02_load_cleaned_data.sql
\i sql/03_analysis_queries.sql
```

For Power BI, import the processed CSV files from `data/processed` or connect to
PostgreSQL after running the SQL load scripts.

## Resume Bullets

Equipment Maintenance & Operations Intelligence  
SQL | Python | Pandas | Power BI | Statistics

- Analyzed equipment sensor and maintenance data using Python, SQL, and
  statistical techniques to identify downtime trends, failure patterns, and
  maintenance risk indicators.
- Developed an interactive Power BI dashboard with DAX-based KPIs to monitor
  equipment health, failure frequency, downtime, and maintenance priorities.

## Interview Explanation

This project simulates how a BI analyst would support industrial maintenance and
operations teams. I started with raw equipment, sensor, failure, and maintenance
data, cleaned it in Python, validated relationships between tables, and created
processed fact and dimension tables. I then designed PostgreSQL analysis queries
for downtime, failure frequency, repeated failures, maintenance trends, and
sensor abnormality checks.

The Power BI dashboard is designed around three user questions: what is the
current operations picture, which equipment shows health concerns, and where
should maintenance teams focus next. The project avoids unsupported conclusions:
the insight report is generated from analysis outputs and should be refreshed
whenever the data changes.

