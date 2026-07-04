"""
Clean, validate, and prepare dashboard-ready tables.

Main tasks:
1. Load raw equipment, sensor, failure, and maintenance data.
2. Check missing values and duplicates.
3. Standardize categories and fix data types.
4. Validate equipment IDs across all tables.
5. Detect impossible sensor readings while retaining meaningful extremes.
6. Create BI-ready fact and dimension tables plus KPI/priority outputs.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

EQUIPMENT_BASELINES = {
    "Pump": {"temperature": 64, "vibration": 3.5, "pressure": 92, "rpm": 1750},
    "Compressor": {"temperature": 78, "vibration": 4.4, "pressure": 145, "rpm": 3600},
    "Conveyor": {"temperature": 52, "vibration": 2.8, "pressure": 45, "rpm": 900},
    "CNC Machine": {"temperature": 58, "vibration": 2.6, "pressure": 80, "rpm": 2200},
    "Boiler": {"temperature": 93, "vibration": 3.2, "pressure": 215, "rpm": 820},
    "Generator": {"temperature": 84, "vibration": 4.0, "pressure": 120, "rpm": 1800},
    "Packaging Line": {"temperature": 49, "vibration": 2.4, "pressure": 58, "rpm": 1250},
    "Injection Molder": {"temperature": 88, "vibration": 3.7, "pressure": 168, "rpm": 1450},
}

PLANT_LOCATION_MAP = {
    "plant a - north": "Plant A - North",
    "plant a-north": "Plant A - North",
    "plant b - south": "Plant B - South",
    "plant b-south": "Plant B - South",
    "plant c - east": "Plant C - East",
    "plant c-east": "Plant C - East",
    "plant d - west": "Plant D - West",
    "plant d-west": "Plant D - West",
}

STATUS_MAP = {
    "operational": "Operational",
    "under maintenance": "Under Maintenance",
    "standby": "Standby",
    "offline": "Offline",
}

MAINTENANCE_TYPE_MAP = {
    "preventive": "Preventive",
    "corrective": "Corrective",
    "inspection": "Inspection",
    "emergency": "Emergency",
}

SEVERITY_MAP = {
    "minor": "Minor",
    "moderate": "Moderate",
    "major": "Major",
    "critical": "Critical",
}


def standardize_text(value: object, mapping: dict[str, str], default: str = "Unknown") -> str:
    """Normalize a text value and map it to a business-approved label."""
    if pd.isna(value):
        return default
    cleaned = str(value).strip().lower()
    return mapping.get(cleaned, str(value).strip().title())


def add_quality_row(
    rows: list[dict[str, object]],
    table_name: str,
    check_name: str,
    issue_count: int,
    action_taken: str,
) -> None:
    rows.append(
        {
            "table_name": table_name,
            "check_name": check_name,
            "issue_count": int(issue_count),
            "action_taken": action_taken,
        }
    )


def clean_equipment(equipment: pd.DataFrame, quality_rows: list[dict[str, object]]) -> pd.DataFrame:
    add_quality_row(
        quality_rows,
        "equipment",
        "duplicate_equipment_id",
        equipment.duplicated(subset=["equipment_id"]).sum(),
        "Dropped duplicate equipment_id records and kept first occurrence.",
    )
    add_quality_row(
        quality_rows,
        "equipment",
        "missing_values_before_cleaning",
        int(equipment.isna().sum().sum()),
        "Filled manufacturer blanks with Unknown Manufacturer where needed.",
    )

    equipment = equipment.drop_duplicates(subset=["equipment_id"]).copy()
    equipment["equipment_id"] = equipment["equipment_id"].astype(str).str.strip()
    equipment["equipment_type"] = equipment["equipment_type"].astype(str).str.strip()
    equipment["installation_date"] = pd.to_datetime(equipment["installation_date"], errors="coerce")
    equipment["plant_location"] = equipment["plant_location"].apply(
        lambda value: standardize_text(value, PLANT_LOCATION_MAP)
    )
    equipment["manufacturer"] = equipment["manufacturer"].fillna("Unknown Manufacturer").astype(str).str.strip()
    equipment["operational_status"] = equipment["operational_status"].apply(
        lambda value: standardize_text(value, STATUS_MAP)
    )

    invalid_install_dates = equipment["installation_date"].isna().sum()
    add_quality_row(
        quality_rows,
        "equipment",
        "invalid_installation_dates",
        invalid_install_dates,
        "Rows retained; invalid dates are blank for analyst review.",
    )
    return equipment


def clean_failures(
    failures: pd.DataFrame,
    equipment: pd.DataFrame,
    quality_rows: list[dict[str, object]],
) -> pd.DataFrame:
    add_quality_row(
        quality_rows,
        "failures",
        "duplicate_failure_id",
        failures.duplicated(subset=["failure_id"]).sum(),
        "Dropped duplicate failure_id records and kept first occurrence.",
    )
    failures = failures.drop_duplicates(subset=["failure_id"]).copy()
    failures["failure_id"] = failures["failure_id"].astype(str).str.strip()
    failures["equipment_id"] = failures["equipment_id"].astype(str).str.strip()
    failures["failure_date"] = pd.to_datetime(failures["failure_date"], errors="coerce")
    failures["failure_type"] = failures["failure_type"].astype(str).str.strip().str.title()
    failures["severity"] = failures["severity"].apply(lambda value: standardize_text(value, SEVERITY_MAP))
    failures["downtime_hours"] = pd.to_numeric(failures["downtime_hours"], errors="coerce")

    invalid_ids = ~failures["equipment_id"].isin(equipment["equipment_id"])
    add_quality_row(
        quality_rows,
        "failures",
        "invalid_equipment_id",
        invalid_ids.sum(),
        "Removed failure records without a matching equipment_id.",
    )
    failures = failures.loc[~invalid_ids].copy()

    invalid_downtime = failures["downtime_hours"].lt(0) | failures["downtime_hours"].isna()
    add_quality_row(
        quality_rows,
        "failures",
        "invalid_downtime_hours",
        invalid_downtime.sum(),
        "Removed rows with missing or negative downtime.",
    )
    failures = failures.loc[~invalid_downtime].copy()
    failures["failure_month"] = failures["failure_date"].dt.to_period("M").astype(str)
    return failures


def clean_maintenance(
    maintenance: pd.DataFrame,
    equipment: pd.DataFrame,
    quality_rows: list[dict[str, object]],
) -> pd.DataFrame:
    add_quality_row(
        quality_rows,
        "maintenance",
        "duplicate_maintenance_id",
        maintenance.duplicated(subset=["maintenance_id"]).sum(),
        "Dropped duplicate maintenance_id records and kept first occurrence.",
    )
    maintenance = maintenance.drop_duplicates(subset=["maintenance_id"]).copy()
    maintenance["maintenance_id"] = maintenance["maintenance_id"].astype(str).str.strip()
    maintenance["equipment_id"] = maintenance["equipment_id"].astype(str).str.strip()
    maintenance["maintenance_date"] = pd.to_datetime(maintenance["maintenance_date"], errors="coerce")
    maintenance["maintenance_type"] = maintenance["maintenance_type"].apply(
        lambda value: standardize_text(value, MAINTENANCE_TYPE_MAP)
    )
    maintenance["maintenance_duration"] = pd.to_numeric(
        maintenance["maintenance_duration"], errors="coerce"
    )
    maintenance["maintenance_cost"] = pd.to_numeric(maintenance["maintenance_cost"], errors="coerce")
    maintenance["technician_team"] = maintenance["technician_team"].fillna("Unassigned").astype(str).str.strip()

    invalid_ids = ~maintenance["equipment_id"].isin(equipment["equipment_id"])
    add_quality_row(
        quality_rows,
        "maintenance",
        "invalid_equipment_id",
        invalid_ids.sum(),
        "Removed maintenance records without a matching equipment_id.",
    )
    maintenance = maintenance.loc[~invalid_ids].copy()

    invalid_duration = maintenance["maintenance_duration"].lt(0) | maintenance["maintenance_duration"].isna()
    invalid_cost = maintenance["maintenance_cost"].lt(0) | maintenance["maintenance_cost"].isna()
    add_quality_row(
        quality_rows,
        "maintenance",
        "invalid_duration_or_cost",
        (invalid_duration | invalid_cost).sum(),
        "Removed rows with missing or negative duration/cost.",
    )
    maintenance = maintenance.loc[~(invalid_duration | invalid_cost)].copy()
    maintenance["maintenance_month"] = maintenance["maintenance_date"].dt.to_period("M").astype(str)
    return maintenance


def clean_sensor_readings(
    sensors: pd.DataFrame,
    equipment: pd.DataFrame,
    quality_rows: list[dict[str, object]],
) -> pd.DataFrame:
    duplicate_count = sensors.duplicated(subset=["equipment_id", "timestamp"]).sum()
    add_quality_row(
        quality_rows,
        "sensor_readings",
        "duplicate_equipment_timestamp",
        duplicate_count,
        "Dropped duplicate sensor readings for the same equipment timestamp.",
    )
    sensors = sensors.drop_duplicates(subset=["equipment_id", "timestamp"]).copy()
    sensors["equipment_id"] = sensors["equipment_id"].astype(str).str.strip()
    sensors["timestamp"] = pd.to_datetime(sensors["timestamp"], errors="coerce")

    invalid_ids = ~sensors["equipment_id"].isin(equipment["equipment_id"])
    add_quality_row(
        quality_rows,
        "sensor_readings",
        "invalid_equipment_id",
        invalid_ids.sum(),
        "Removed sensor records without a matching equipment_id.",
    )
    sensors = sensors.loc[~invalid_ids].copy()

    numeric_columns = [
        "temperature",
        "vibration",
        "pressure",
        "rotational_speed",
        "operating_hours",
    ]
    for column in numeric_columns:
        sensors[column] = pd.to_numeric(sensors[column], errors="coerce")

    impossible_rules = {
        "temperature": sensors["temperature"].lt(-40) | sensors["temperature"].gt(250),
        "vibration": sensors["vibration"].lt(0) | sensors["vibration"].gt(50),
        "pressure": sensors["pressure"].lt(0) | sensors["pressure"].gt(500),
        "rotational_speed": sensors["rotational_speed"].lt(0) | sensors["rotational_speed"].gt(10000),
        "operating_hours": sensors["operating_hours"].lt(0),
    }
    sensors["impossible_reading_flag"] = False
    for column, mask in impossible_rules.items():
        add_quality_row(
            quality_rows,
            "sensor_readings",
            f"impossible_{column}",
            mask.sum(),
            "Set impossible values to blank; kept row for timestamp continuity.",
        )
        sensors.loc[mask, column] = np.nan
        sensors.loc[mask, "impossible_reading_flag"] = True

    sensors = sensors.merge(
        equipment[["equipment_id", "equipment_type", "plant_location"]],
        on="equipment_id",
        how="left",
    )
    sensors["reading_date"] = sensors["timestamp"].dt.date.astype(str)
    sensors["reading_month"] = sensors["timestamp"].dt.to_period("M").astype(str)

    for metric in ["temperature", "vibration", "pressure", "rpm"]:
        sensors[f"baseline_{metric}"] = sensors["equipment_type"].map(
            {key: value[metric] for key, value in EQUIPMENT_BASELINES.items()}
        )

    sensors["abnormal_temperature_flag"] = sensors["temperature"] > (
        sensors["baseline_temperature"] + 18
    )
    sensors["abnormal_vibration_flag"] = sensors["vibration"] > (
        sensors["baseline_vibration"] + 2.0
    )
    sensors["abnormal_pressure_flag"] = (
        sensors["pressure"] > (sensors["baseline_pressure"] * 1.22)
    ) | (sensors["pressure"] < (sensors["baseline_pressure"] * 0.72))
    sensors["abnormal_speed_flag"] = (
        sensors["rotational_speed"] > (sensors["baseline_rpm"] * 1.18)
    ) | (sensors["rotational_speed"] < (sensors["baseline_rpm"] * 0.82))
    flag_columns = [
        "abnormal_temperature_flag",
        "abnormal_vibration_flag",
        "abnormal_pressure_flag",
        "abnormal_speed_flag",
    ]
    sensors[flag_columns] = sensors[flag_columns].fillna(False)
    sensors["abnormal_reading_flag"] = sensors[flag_columns].any(axis=1)
    sensors["sensor_reading_id"] = np.arange(1, len(sensors) + 1)

    retained_extremes = int(sensors["abnormal_reading_flag"].sum())
    add_quality_row(
        quality_rows,
        "sensor_readings",
        "meaningful_extreme_readings_retained",
        retained_extremes,
        "Flagged operational extremes as abnormal; did not delete them as outliers.",
    )

    export_columns = [
        "sensor_reading_id",
        "timestamp",
        "reading_date",
        "reading_month",
        "equipment_id",
        "equipment_type",
        "plant_location",
        "temperature",
        "vibration",
        "pressure",
        "rotational_speed",
        "operating_hours",
        "abnormal_temperature_flag",
        "abnormal_vibration_flag",
        "abnormal_pressure_flag",
        "abnormal_speed_flag",
        "abnormal_reading_flag",
        "impossible_reading_flag",
    ]
    return sensors[export_columns]


def create_equipment_priority(
    equipment: pd.DataFrame,
    sensors: pd.DataFrame,
    failures: pd.DataFrame,
    maintenance: pd.DataFrame,
) -> pd.DataFrame:
    downtime = failures.groupby("equipment_id", as_index=False).agg(
        failure_count=("failure_id", "nunique"),
        total_downtime_hours=("downtime_hours", "sum"),
        avg_downtime_hours=("downtime_hours", "mean"),
        last_failure_date=("failure_date", "max"),
    )
    abnormal = sensors.groupby("equipment_id", as_index=False).agg(
        sensor_reading_count=("sensor_reading_id", "count"),
        abnormal_reading_count=("abnormal_reading_flag", "sum"),
    )
    abnormal["abnormal_reading_rate"] = (
        abnormal["abnormal_reading_count"] / abnormal["sensor_reading_count"]
    )
    maint = maintenance.groupby("equipment_id", as_index=False).agg(
        maintenance_count=("maintenance_id", "nunique"),
        total_maintenance_cost=("maintenance_cost", "sum"),
        avg_maintenance_duration=("maintenance_duration", "mean"),
    )

    priority = equipment.merge(downtime, on="equipment_id", how="left")
    priority = priority.merge(abnormal, on="equipment_id", how="left")
    priority = priority.merge(maint, on="equipment_id", how="left")
    fill_zero = [
        "failure_count",
        "total_downtime_hours",
        "avg_downtime_hours",
        "sensor_reading_count",
        "abnormal_reading_count",
        "abnormal_reading_rate",
        "maintenance_count",
        "total_maintenance_cost",
        "avg_maintenance_duration",
    ]
    priority[fill_zero] = priority[fill_zero].fillna(0)

    score_inputs = {
        "downtime_score": "total_downtime_hours",
        "failure_score": "failure_count",
        "abnormal_score": "abnormal_reading_rate",
        "maintenance_cost_score": "total_maintenance_cost",
    }
    for score_name, source_col in score_inputs.items():
        priority[score_name] = priority[source_col].rank(pct=True, method="average").fillna(0)

    priority["priority_score"] = (
        priority["downtime_score"] * 0.40
        + priority["failure_score"] * 0.30
        + priority["abnormal_score"] * 0.20
        + priority["maintenance_cost_score"] * 0.10
    ).round(3)
    priority["priority_bucket"] = pd.cut(
        priority["priority_score"],
        bins=[-0.01, 0.45, 0.75, 1.01],
        labels=["Low", "Medium", "High"],
    ).astype(str)
    priority.loc[
        (priority["total_downtime_hours"] >= priority["total_downtime_hours"].quantile(0.90))
        & (priority["failure_count"] > 0),
        "priority_bucket",
    ] = "High"

    export_columns = [
        "equipment_id",
        "equipment_type",
        "plant_location",
        "operational_status",
        "failure_count",
        "total_downtime_hours",
        "avg_downtime_hours",
        "last_failure_date",
        "sensor_reading_count",
        "abnormal_reading_count",
        "abnormal_reading_rate",
        "maintenance_count",
        "total_maintenance_cost",
        "avg_maintenance_duration",
        "priority_score",
        "priority_bucket",
    ]
    return priority[export_columns].sort_values(
        ["priority_bucket", "priority_score", "total_downtime_hours"],
        ascending=[True, False, False],
    )


def create_monthly_summary(
    sensors: pd.DataFrame,
    failures: pd.DataFrame,
    maintenance: pd.DataFrame,
) -> pd.DataFrame:
    failure_monthly = failures.groupby("failure_month", as_index=False).agg(
        failure_count=("failure_id", "nunique"),
        downtime_hours=("downtime_hours", "sum"),
    )
    failure_monthly = failure_monthly.rename(columns={"failure_month": "month"})
    maintenance_monthly = maintenance.groupby("maintenance_month", as_index=False).agg(
        maintenance_count=("maintenance_id", "nunique"),
        maintenance_duration_hours=("maintenance_duration", "sum"),
        maintenance_cost=("maintenance_cost", "sum"),
    )
    maintenance_monthly = maintenance_monthly.rename(columns={"maintenance_month": "month"})
    sensor_monthly = sensors.groupby("reading_month", as_index=False).agg(
        sensor_reading_count=("sensor_reading_id", "count"),
        abnormal_reading_count=("abnormal_reading_flag", "sum"),
    )
    sensor_monthly = sensor_monthly.rename(columns={"reading_month": "month"})

    months = pd.DataFrame(
        {"month": pd.period_range("2024-01", "2025-12", freq="M").astype(str)}
    )
    monthly = months.merge(failure_monthly, on="month", how="left")
    monthly = monthly.merge(maintenance_monthly, on="month", how="left")
    monthly = monthly.merge(sensor_monthly, on="month", how="left")
    numeric_columns = [col for col in monthly.columns if col != "month"]
    monthly[numeric_columns] = monthly[numeric_columns].fillna(0)
    monthly["abnormal_reading_rate"] = (
        monthly["abnormal_reading_count"] / monthly["sensor_reading_count"].replace(0, np.nan)
    ).fillna(0)
    return monthly


def calculate_mtbf_days(failures: pd.DataFrame) -> float | None:
    """Calculate mean days between failures for equipment with repeated failures."""
    if failures.empty:
        return None
    ordered = failures.sort_values(["equipment_id", "failure_date"]).copy()
    ordered["previous_failure_date"] = ordered.groupby("equipment_id")["failure_date"].shift(1)
    ordered["days_between_failures"] = (
        ordered["failure_date"] - ordered["previous_failure_date"]
    ).dt.days
    intervals = ordered["days_between_failures"].dropna()
    if intervals.empty:
        return None
    return round(float(intervals.mean()), 1)


def create_kpi_snapshot(
    equipment: pd.DataFrame,
    failures: pd.DataFrame,
    maintenance: pd.DataFrame,
    priority: pd.DataFrame,
) -> pd.DataFrame:
    total_equipment = equipment["equipment_id"].nunique()
    operational_equipment = equipment.loc[
        equipment["operational_status"].eq("Operational"), "equipment_id"
    ].nunique()
    total_downtime = float(failures["downtime_hours"].sum())
    failure_count = failures["failure_id"].nunique()
    maintenance_count = maintenance["maintenance_id"].nunique()
    mtbf_days = calculate_mtbf_days(failures)

    rows = [
        {
            "kpi_name": "Total Equipment",
            "kpi_value": total_equipment,
            "kpi_definition": "Distinct equipment assets in the cleaned equipment table.",
        },
        {
            "kpi_name": "Operational Equipment Rate",
            "kpi_value": round(operational_equipment / total_equipment, 4),
            "kpi_definition": "Operational equipment divided by total equipment.",
        },
        {
            "kpi_name": "Total Downtime Hours",
            "kpi_value": round(total_downtime, 2),
            "kpi_definition": "Sum of downtime_hours across cleaned failure records.",
        },
        {
            "kpi_name": "Failure Count",
            "kpi_value": failure_count,
            "kpi_definition": "Distinct failure events in the cleaned failure table.",
        },
        {
            "kpi_name": "Average Downtime per Failure",
            "kpi_value": round(total_downtime / failure_count, 2) if failure_count else 0,
            "kpi_definition": "Total downtime hours divided by failure count.",
        },
        {
            "kpi_name": "Maintenance Frequency",
            "kpi_value": round(maintenance_count / total_equipment, 2),
            "kpi_definition": "Maintenance events per equipment asset in the analysis period.",
        },
        {
            "kpi_name": "High Priority Equipment Count",
            "kpi_value": int(priority["priority_bucket"].eq("High").sum()),
            "kpi_definition": "Equipment scored High using downtime, failure, abnormal sensor, and cost signals.",
        },
    ]
    if mtbf_days is not None:
        rows.append(
            {
                "kpi_name": "MTBF Days",
                "kpi_value": mtbf_days,
                "kpi_definition": "Average days between failures for equipment with two or more failures.",
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    quality_rows: list[dict[str, object]] = []
    equipment_raw = pd.read_csv(RAW_DIR / "equipment.csv")
    sensors_raw = pd.read_csv(RAW_DIR / "sensor_readings.csv")
    failures_raw = pd.read_csv(RAW_DIR / "failures.csv")
    maintenance_raw = pd.read_csv(RAW_DIR / "maintenance.csv")

    equipment = clean_equipment(equipment_raw, quality_rows)
    failures = clean_failures(failures_raw, equipment, quality_rows)
    maintenance = clean_maintenance(maintenance_raw, equipment, quality_rows)
    sensors = clean_sensor_readings(sensors_raw, equipment, quality_rows)

    priority = create_equipment_priority(equipment, sensors, failures, maintenance)
    monthly_summary = create_monthly_summary(sensors, failures, maintenance)
    kpi_snapshot = create_kpi_snapshot(equipment, failures, maintenance, priority)
    data_quality = pd.DataFrame(quality_rows)

    equipment.to_csv(PROCESSED_DIR / "equipment_clean.csv", index=False)
    sensors.to_csv(PROCESSED_DIR / "sensor_readings_clean.csv", index=False)
    failures.to_csv(PROCESSED_DIR / "failures_clean.csv", index=False)
    maintenance.to_csv(PROCESSED_DIR / "maintenance_clean.csv", index=False)
    priority.to_csv(PROCESSED_DIR / "equipment_priority.csv", index=False)
    monthly_summary.to_csv(PROCESSED_DIR / "monthly_operations_summary.csv", index=False)
    kpi_snapshot.to_csv(PROCESSED_DIR / "kpi_snapshot.csv", index=False)
    data_quality.to_csv(PROCESSED_DIR / "data_quality_summary.csv", index=False)

    print("Cleaning and validation completed successfully.")
    print(f"Clean equipment: {len(equipment):,} rows")
    print(f"Clean sensor readings: {len(sensors):,} rows")
    print(f"Clean failures: {len(failures):,} rows")
    print(f"Clean maintenance events: {len(maintenance):,} rows")
    print(f"High priority equipment: {priority['priority_bucket'].eq('High').sum():,}")


if __name__ == "__main__":
    main()

