"""
Exploratory analysis for Equipment Maintenance & Operations Intelligence.

This script creates recruiter-friendly analysis outputs from the cleaned data:
- summary statistics
- failure and downtime analysis
- maintenance trend analysis
- sensor/failure association checks
- recurring failure and post-maintenance review
- business insights report based on the actual generated data
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
REPORTS_DIR = PROJECT_ROOT / "reports"
OUTPUT_DIR = REPORTS_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def load_processed_data() -> dict[str, pd.DataFrame]:
    return {
        "equipment": pd.read_csv(PROCESSED_DIR / "equipment_clean.csv", parse_dates=["installation_date"]),
        "sensors": pd.read_csv(PROCESSED_DIR / "sensor_readings_clean.csv", parse_dates=["timestamp"]),
        "failures": pd.read_csv(PROCESSED_DIR / "failures_clean.csv", parse_dates=["failure_date"]),
        "maintenance": pd.read_csv(PROCESSED_DIR / "maintenance_clean.csv", parse_dates=["maintenance_date"]),
        "priority": pd.read_csv(PROCESSED_DIR / "equipment_priority.csv", parse_dates=["last_failure_date"]),
        "monthly": pd.read_csv(PROCESSED_DIR / "monthly_operations_summary.csv"),
        "kpis": pd.read_csv(PROCESSED_DIR / "kpi_snapshot.csv"),
    }


def write_markdown(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def create_failure_next_window(sensors: pd.DataFrame, failures: pd.DataFrame, days: int = 7) -> pd.DataFrame:
    """Flag readings followed by a failure for the same equipment within N days."""
    failure_lookup = {
        equipment_id: sorted(group["failure_date"].dt.normalize().tolist())
        for equipment_id, group in failures.groupby("equipment_id")
    }

    sensor_eval = sensors.copy()
    sensor_eval["reading_date_ts"] = sensor_eval["timestamp"].dt.normalize()
    flags: list[bool] = []
    for equipment_id, reading_date in zip(sensor_eval["equipment_id"], sensor_eval["reading_date_ts"], strict=True):
        has_future_failure = any(
            0 <= (failure_date - reading_date).days <= days
            for failure_date in failure_lookup.get(equipment_id, [])
        )
        flags.append(has_future_failure)
    sensor_eval[f"failure_next_{days}_days"] = flags
    return sensor_eval


def analyze_sensor_failure_association(
    sensors: pd.DataFrame,
    failures: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    sensor_eval = create_failure_next_window(sensors, failures, days=7)
    correlation_columns = [
        "temperature",
        "vibration",
        "pressure",
        "rotational_speed",
        "operating_hours",
        "abnormal_reading_flag",
    ]
    sensor_eval["failure_next_7_days_int"] = sensor_eval["failure_next_7_days"].astype(int)
    correlations = []
    for column in correlation_columns:
        series = sensor_eval[column]
        if series.notna().sum() == 0:
            corr_value = np.nan
        else:
            corr_value = series.astype(float).corr(sensor_eval["failure_next_7_days_int"])
        correlations.append(
            {
                "sensor_metric": column,
                "correlation_with_failure_next_7_days": round(float(corr_value), 4)
                if pd.notna(corr_value)
                else np.nan,
            }
        )

    association = (
        sensor_eval.groupby("abnormal_reading_flag", as_index=False)
        .agg(
            reading_count=("sensor_reading_id", "count"),
            readings_before_failure=("failure_next_7_days", "sum"),
        )
        .assign(
            failure_next_7_days_rate=lambda frame: (
                frame["readings_before_failure"] / frame["reading_count"]
            ).round(4)
        )
    )
    return pd.DataFrame(correlations), association


def analyze_post_maintenance_failures(
    maintenance: pd.DataFrame,
    failures: pd.DataFrame,
) -> pd.DataFrame:
    maintenance_small = maintenance[["equipment_id", "maintenance_date", "maintenance_type"]].copy()
    failure_small = failures[["equipment_id", "failure_id", "failure_date", "failure_type", "downtime_hours"]].copy()
    rows: list[dict[str, object]] = []

    for _, failure in failure_small.iterrows():
        previous_maintenance = maintenance_small[
            (maintenance_small["equipment_id"].eq(failure["equipment_id"]))
            & (maintenance_small["maintenance_date"].le(failure["failure_date"]))
        ].sort_values("maintenance_date")
        if previous_maintenance.empty:
            continue
        last_maintenance = previous_maintenance.iloc[-1]
        days_since = int((failure["failure_date"] - last_maintenance["maintenance_date"]).days)
        if days_since <= 30:
            rows.append(
                {
                    "equipment_id": failure["equipment_id"],
                    "failure_id": failure["failure_id"],
                    "failure_date": failure["failure_date"],
                    "failure_type": failure["failure_type"],
                    "downtime_hours": failure["downtime_hours"],
                    "last_maintenance_date": last_maintenance["maintenance_date"],
                    "last_maintenance_type": last_maintenance["maintenance_type"],
                    "days_since_maintenance": days_since,
                }
            )
    return pd.DataFrame(rows)


def create_outputs(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    equipment = data["equipment"]
    sensors = data["sensors"]
    failures = data["failures"]
    maintenance = data["maintenance"]
    priority = data["priority"]

    failures_enriched = failures.merge(
        equipment[["equipment_id", "equipment_type", "plant_location", "manufacturer"]],
        on="equipment_id",
        how="left",
    )

    sensor_summary = sensors[
        ["temperature", "vibration", "pressure", "rotational_speed", "operating_hours"]
    ].describe().round(2)
    downtime_distribution = failures["downtime_hours"].describe(percentiles=[0.25, 0.5, 0.75, 0.9]).round(2)
    equipment_downtime = (
        failures_enriched.groupby(
            ["equipment_id", "equipment_type", "plant_location"], as_index=False
        )
        .agg(
            failure_count=("failure_id", "nunique"),
            total_downtime_hours=("downtime_hours", "sum"),
            avg_downtime_hours=("downtime_hours", "mean"),
        )
        .sort_values("total_downtime_hours", ascending=False)
    )
    failure_type_frequency = (
        failures_enriched.groupby("failure_type", as_index=False)
        .agg(
            failure_count=("failure_id", "nunique"),
            total_downtime_hours=("downtime_hours", "sum"),
            avg_downtime_hours=("downtime_hours", "mean"),
        )
        .sort_values(["failure_count", "total_downtime_hours"], ascending=False)
    )
    failure_by_equipment_type = (
        failures_enriched.groupby("equipment_type", as_index=False)
        .agg(
            failure_count=("failure_id", "nunique"),
            total_downtime_hours=("downtime_hours", "sum"),
            avg_downtime_hours=("downtime_hours", "mean"),
        )
        .sort_values(["failure_count", "total_downtime_hours"], ascending=False)
    )
    downtime_by_plant = (
        failures_enriched.groupby("plant_location", as_index=False)
        .agg(
            failure_count=("failure_id", "nunique"),
            total_downtime_hours=("downtime_hours", "sum"),
            avg_downtime_hours=("downtime_hours", "mean"),
        )
        .sort_values("total_downtime_hours", ascending=False)
    )
    maintenance_trend = (
        maintenance.groupby("maintenance_month", as_index=False)
        .agg(
            maintenance_count=("maintenance_id", "nunique"),
            maintenance_duration_hours=("maintenance_duration", "sum"),
            maintenance_cost=("maintenance_cost", "sum"),
        )
        .sort_values("maintenance_month")
    )
    recurring_failures = failures.sort_values(["equipment_id", "failure_date"]).copy()
    recurring_failures["previous_failure_date"] = recurring_failures.groupby("equipment_id")[
        "failure_date"
    ].shift(1)
    recurring_failures["days_since_previous_failure"] = (
        recurring_failures["failure_date"] - recurring_failures["previous_failure_date"]
    ).dt.days
    recurring_failures = recurring_failures[
        recurring_failures["days_since_previous_failure"].notna()
    ].merge(equipment[["equipment_id", "equipment_type", "plant_location"]], on="equipment_id", how="left")
    sensor_correlations, sensor_association = analyze_sensor_failure_association(sensors, failures)
    post_maintenance_failures = analyze_post_maintenance_failures(maintenance, failures)

    outputs = {
        "sensor_summary": sensor_summary.reset_index().rename(columns={"index": "statistic"}),
        "downtime_distribution": downtime_distribution.reset_index().rename(
            columns={"index": "statistic", "downtime_hours": "value"}
        ),
        "equipment_downtime_ranking": equipment_downtime,
        "failure_type_frequency": failure_type_frequency,
        "failure_by_equipment_type": failure_by_equipment_type,
        "downtime_by_plant": downtime_by_plant,
        "maintenance_trend": maintenance_trend,
        "recurring_failures": recurring_failures,
        "sensor_failure_correlation": sensor_correlations,
        "sensor_failure_association": sensor_association,
        "post_maintenance_failures": post_maintenance_failures,
        "high_priority_equipment": priority[priority["priority_bucket"].eq("High")].copy(),
    }
    for name, frame in outputs.items():
        frame.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
    return outputs


def format_currency(value: float) -> str:
    return f"${value:,.0f}"


def generate_eda_summary(data: dict[str, pd.DataFrame], outputs: dict[str, pd.DataFrame]) -> str:
    kpis = data["kpis"].copy()
    kpi_lines = "\n".join(
        f"- {row.kpi_name}: {row.kpi_value} ({row.kpi_definition})"
        for row in kpis.itertuples(index=False)
    )
    top_downtime = outputs["equipment_downtime_ranking"].head(5)
    top_downtime_lines = "\n".join(
        f"- {row.equipment_id} ({row.equipment_type}, {row.plant_location}): "
        f"{row.total_downtime_hours:.1f} hours across {int(row.failure_count)} failures"
        for row in top_downtime.itertuples(index=False)
    )
    plant_lines = "\n".join(
        f"- {row.plant_location}: {row.total_downtime_hours:.1f} downtime hours, "
        f"{int(row.failure_count)} failures"
        for row in outputs["downtime_by_plant"].itertuples(index=False)
    )
    type_lines = "\n".join(
        f"- {row.equipment_type}: {int(row.failure_count)} failures, "
        f"{row.total_downtime_hours:.1f} downtime hours"
        for row in outputs["failure_by_equipment_type"].head(8).itertuples(index=False)
    )
    maintenance_total = data["maintenance"]["maintenance_cost"].sum()
    downtime_quantiles = outputs["downtime_distribution"]
    downtime_lines = "\n".join(
        f"- {row.statistic}: {row.value}"
        for row in downtime_quantiles.itertuples(index=False)
    )

    return f"""# Exploratory Data Analysis Summary

This summary is generated from the cleaned sample dataset. Replace the CSV files
with real operating data and rerun the scripts to refresh the results.

## KPI Snapshot

{kpi_lines}

## Sensor Summary

The detailed statistics are saved to `reports/outputs/sensor_summary.csv`.
The cleaning workflow keeps meaningful extreme readings and flags them as
abnormal, while impossible readings are set to blank and tracked in
`data/processed/data_quality_summary.csv`.

## Downtime Distribution

{downtime_lines}

## Top Downtime Equipment

{top_downtime_lines}

## Failure Frequency by Equipment Type

{type_lines}

## Downtime by Plant Location

{plant_lines}

## Maintenance Trend

Total maintenance spend in the sample period is {format_currency(maintenance_total)}.
Monthly maintenance counts, duration, and cost are saved to
`reports/outputs/maintenance_trend.csv`.

## Sensor and Failure Association

Correlation outputs are saved to `reports/outputs/sensor_failure_correlation.csv`.
Failure-window rates for abnormal vs normal readings are saved to
`reports/outputs/sensor_failure_association.csv`.
"""


def generate_business_insights(data: dict[str, pd.DataFrame], outputs: dict[str, pd.DataFrame]) -> str:
    """Create cautious business insights from actual analysis output."""
    kpi_lookup = dict(zip(data["kpis"]["kpi_name"], data["kpis"]["kpi_value"], strict=True))
    top_downtime = outputs["equipment_downtime_ranking"].head(5)
    top_type = outputs["failure_by_equipment_type"].head(1)
    top_plant = outputs["downtime_by_plant"].head(1)
    high_priority = outputs["high_priority_equipment"].head(10)
    recurring = outputs["recurring_failures"]
    post_maintenance = outputs["post_maintenance_failures"]
    association = outputs["sensor_failure_association"]

    normal_rate = association.loc[
        association["abnormal_reading_flag"].eq(False), "failure_next_7_days_rate"
    ]
    abnormal_rate = association.loc[
        association["abnormal_reading_flag"].eq(True), "failure_next_7_days_rate"
    ]
    normal_rate_value = float(normal_rate.iloc[0]) if not normal_rate.empty else 0.0
    abnormal_rate_value = float(abnormal_rate.iloc[0]) if not abnormal_rate.empty else 0.0
    if abnormal_rate_value > normal_rate_value * 1.5 and abnormal_rate_value > 0:
        sensor_statement = (
            "Abnormal sensor readings show a higher failure-window rate than normal readings "
            f"({abnormal_rate_value:.2%} vs {normal_rate_value:.2%}). This suggests they are "
            "useful operational warning indicators in the sample data."
        )
    elif abnormal_rate_value > normal_rate_value:
        sensor_statement = (
            "Abnormal sensor readings have a slightly higher failure-window rate than normal "
            f"readings ({abnormal_rate_value:.2%} vs {normal_rate_value:.2%}). Treat this as a "
            "monitoring signal, not a standalone root-cause conclusion."
        )
    else:
        sensor_statement = (
            "The sample data does not show a stronger failure-window rate for abnormal readings "
            f"({abnormal_rate_value:.2%} vs {normal_rate_value:.2%}). More historical data or "
            "sensor-specific thresholds may be needed."
        )

    top_downtime_lines = "\n".join(
        f"- {row.equipment_id} ({row.equipment_type}, {row.plant_location}) contributed "
        f"{row.total_downtime_hours:.1f} downtime hours across {int(row.failure_count)} failures."
        for row in top_downtime.itertuples(index=False)
    )
    priority_lines = "\n".join(
        f"- {row.equipment_id}: score {row.priority_score:.3f}, "
        f"{row.total_downtime_hours:.1f} downtime hours, {int(row.failure_count)} failures, "
        f"{row.abnormal_reading_rate:.2%} abnormal reading rate."
        for row in high_priority.itertuples(index=False)
    )
    if not priority_lines:
        priority_lines = "- No equipment is currently classified as High priority in the sample output."

    recurring_summary = (
        recurring.groupby("equipment_id", as_index=False)
        .agg(
            repeated_failure_events=("failure_id", "count"),
            median_days_between_failures=("days_since_previous_failure", "median"),
        )
        .sort_values(["repeated_failure_events", "median_days_between_failures"], ascending=[False, True])
        .head(5)
    )
    recurring_lines = "\n".join(
        f"- {row.equipment_id}: {int(row.repeated_failure_events)} repeated failure intervals, "
        f"median {row.median_days_between_failures:.0f} days between failures."
        for row in recurring_summary.itertuples(index=False)
    )
    if not recurring_lines:
        recurring_lines = "- No repeated failure intervals are present in the current sample output."

    post_maintenance_summary = (
        post_maintenance.groupby("equipment_id", as_index=False)
        .agg(
            failures_within_30_days=("failure_id", "count"),
            downtime_hours=("downtime_hours", "sum"),
        )
        .sort_values(["failures_within_30_days", "downtime_hours"], ascending=False)
        .head(5)
        if not post_maintenance.empty
        else pd.DataFrame()
    )
    post_maintenance_lines = "\n".join(
        f"- {row.equipment_id}: {int(row.failures_within_30_days)} failures within 30 days "
        f"after maintenance, {row.downtime_hours:.1f} downtime hours."
        for row in post_maintenance_summary.itertuples(index=False)
    )
    if not post_maintenance_lines:
        post_maintenance_lines = "- No failures within 30 days after maintenance were found in the current sample output."

    top_type_statement = (
        f"{top_type.iloc[0]['equipment_type']} has the highest failure count "
        f"({int(top_type.iloc[0]['failure_count'])} failures)."
        if not top_type.empty
        else "No failure records are available."
    )
    top_plant_statement = (
        f"{top_plant.iloc[0]['plant_location']} has the highest downtime contribution "
        f"({top_plant.iloc[0]['total_downtime_hours']:.1f} hours)."
        if not top_plant.empty
        else "No plant downtime records are available."
    )

    return f"""# Business Insights Report

This report is generated from the cleaned sample data in this repository. The
statements below should be refreshed after loading real plant data.

## Executive KPI Snapshot

- Total equipment: {kpi_lookup.get("Total Equipment", 0)}
- Operational equipment rate: {float(kpi_lookup.get("Operational Equipment Rate", 0)):.2%}
- Total downtime hours: {float(kpi_lookup.get("Total Downtime Hours", 0)):,.1f}
- Failure count: {int(kpi_lookup.get("Failure Count", 0))}
- Average downtime per failure: {float(kpi_lookup.get("Average Downtime per Failure", 0)):.1f} hours
- High priority equipment count: {int(kpi_lookup.get("High Priority Equipment Count", 0))}

## Machines Contributing Most Downtime

{top_downtime_lines}

## Equipment Types Failing Most Often

{top_type_statement}
See `reports/outputs/failure_by_equipment_type.csv` for the full breakdown.

## Locations With Operational Issues

{top_plant_statement}
Use this as a prioritization signal for local process review, spare parts
availability, technician coverage, or environmental factors.

## Abnormal Sensor Readings and Failures

{sensor_statement}

## Repeated Failures

{recurring_lines}

## Failures After Maintenance

{post_maintenance_lines}

These records are not proof that maintenance caused the failure. They are a
screening list for follow-up review of maintenance quality, part replacement,
work orders, and operating conditions.

## Equipment Prioritized for Investigation

{priority_lines}

## Recommended Next Questions

- Are the top downtime machines business-critical or production bottlenecks?
- Do repeated failures share the same failure type or technician team?
- Are abnormal vibration and temperature readings concentrated before failures?
- Are high-downtime locations also receiving enough preventive maintenance?
- Should maintenance schedules change for high-priority equipment?
"""


def main() -> None:
    data = load_processed_data()
    outputs = create_outputs(data)
    write_markdown(REPORTS_DIR / "eda_summary.md", generate_eda_summary(data, outputs))
    write_markdown(REPORTS_DIR / "business_insights.md", generate_business_insights(data, outputs))
    print("EDA outputs generated successfully.")
    print(f"Report files written to: {REPORTS_DIR}")
    print(f"CSV analysis outputs written to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()

