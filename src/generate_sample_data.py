"""
Generate realistic sample data for the Equipment Maintenance & Operations
Intelligence portfolio project.

Outputs:
- data/raw/equipment.csv
- data/raw/sensor_readings.csv
- data/raw/failures.csv
- data/raw/maintenance.csv

The synthetic data intentionally includes a small number of duplicates,
missing values, invalid equipment IDs, and impossible sensor readings so the
cleaning workflow demonstrates practical analyst checks.
"""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd


RANDOM_SEED = 42
random.seed(RANDOM_SEED)
rng = np.random.default_rng(RANDOM_SEED)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

START_DATE = datetime(2024, 1, 1)
END_DATE = datetime(2025, 12, 31)

EQUIPMENT_PROFILE = {
    "Pump": {"temperature": 64, "vibration": 3.5, "pressure": 92, "rpm": 1750},
    "Compressor": {"temperature": 78, "vibration": 4.4, "pressure": 145, "rpm": 3600},
    "Conveyor": {"temperature": 52, "vibration": 2.8, "pressure": 45, "rpm": 900},
    "CNC Machine": {"temperature": 58, "vibration": 2.6, "pressure": 80, "rpm": 2200},
    "Boiler": {"temperature": 93, "vibration": 3.2, "pressure": 215, "rpm": 820},
    "Generator": {"temperature": 84, "vibration": 4.0, "pressure": 120, "rpm": 1800},
    "Packaging Line": {"temperature": 49, "vibration": 2.4, "pressure": 58, "rpm": 1250},
    "Injection Molder": {"temperature": 88, "vibration": 3.7, "pressure": 168, "rpm": 1450},
}

FAILURE_TYPES_BY_EQUIPMENT = {
    "Pump": ["Seal Leak", "Bearing Wear", "Overheating", "Pressure Drop"],
    "Compressor": ["Air Leak", "Overheating", "Motor Fault", "Pressure Surge"],
    "Conveyor": ["Belt Misalignment", "Motor Fault", "Roller Jam", "Bearing Wear"],
    "CNC Machine": ["Spindle Fault", "Calibration Drift", "Motor Fault", "Overheating"],
    "Boiler": ["Pressure Surge", "Valve Fault", "Overheating", "Control Fault"],
    "Generator": ["Electrical Fault", "Overheating", "Bearing Wear", "Fuel System Fault"],
    "Packaging Line": ["Sensor Fault", "Jam", "Motor Fault", "Alignment Issue"],
    "Injection Molder": ["Hydraulic Leak", "Pressure Surge", "Overheating", "Control Fault"],
}

SEVERITY_DOWNTIME = {
    "Minor": (1.0, 4.0),
    "Moderate": (4.0, 12.0),
    "Major": (12.0, 36.0),
    "Critical": (36.0, 96.0),
}


def weighted_choice(options: list[str], weights: list[float], size: int) -> np.ndarray:
    """Return weighted random labels."""
    normalized = np.array(weights, dtype=float) / np.sum(weights)
    return rng.choice(options, size=size, p=normalized)


def create_equipment(equipment_count: int = 72) -> pd.DataFrame:
    """Create a dimension-like equipment table."""
    equipment_types = list(EQUIPMENT_PROFILE)
    type_weights = [0.16, 0.13, 0.16, 0.12, 0.08, 0.11, 0.14, 0.10]
    locations = ["Plant A - North", "Plant B - South", "Plant C - East", "Plant D - West"]
    location_weights = [0.29, 0.26, 0.23, 0.22]
    manufacturers = ["Apex Industrial", "NovaMech", "Kinetic Systems", "OmniFab", "VoltEdge"]
    statuses = ["Operational", "Under Maintenance", "Standby", "Offline"]
    status_weights = [0.74, 0.14, 0.08, 0.04]

    install_start = datetime(2015, 1, 1)
    install_end = datetime(2023, 12, 31)
    install_days = (install_end - install_start).days

    equipment = pd.DataFrame(
        {
            "equipment_id": [f"EQ-{idx:03d}" for idx in range(1, equipment_count + 1)],
            "equipment_type": weighted_choice(equipment_types, type_weights, equipment_count),
            "installation_date": [
                (install_start + timedelta(days=int(rng.integers(0, install_days)))).strftime(
                    "%Y-%m-%d"
                )
                for _ in range(equipment_count)
            ],
            "plant_location": weighted_choice(locations, location_weights, equipment_count),
            "manufacturer": weighted_choice(
                manufacturers, [0.23, 0.18, 0.22, 0.20, 0.17], equipment_count
            ),
            "operational_status": weighted_choice(statuses, status_weights, equipment_count),
        }
    )

    # Realistic raw-data imperfections.
    equipment.loc[equipment.sample(frac=0.04, random_state=RANDOM_SEED).index, "plant_location"] = (
        equipment.loc[
            equipment.sample(frac=0.04, random_state=RANDOM_SEED).index, "plant_location"
        ]
        .str.lower()
        .str.replace(" - ", "-", regex=False)
    )
    equipment.loc[5, "manufacturer"] = np.nan
    equipment = pd.concat([equipment, equipment.iloc[[10]]], ignore_index=True)
    return equipment


def severity_for_equipment(equipment_type: str, high_risk: bool) -> str:
    """Sample a severity label with slightly heavier tails for risky assets."""
    if high_risk:
        return str(weighted_choice(["Minor", "Moderate", "Major", "Critical"], [0.22, 0.34, 0.29, 0.15], 1)[0])
    if equipment_type in {"Boiler", "Compressor", "Injection Molder"}:
        return str(weighted_choice(["Minor", "Moderate", "Major", "Critical"], [0.28, 0.37, 0.25, 0.10], 1)[0])
    return str(weighted_choice(["Minor", "Moderate", "Major", "Critical"], [0.38, 0.36, 0.20, 0.06], 1)[0])


def create_failures(equipment: pd.DataFrame) -> pd.DataFrame:
    """Create failure events tied to equipment risk and age."""
    clean_equipment = equipment.drop_duplicates(subset=["equipment_id"]).copy()
    clean_equipment["installation_date"] = pd.to_datetime(clean_equipment["installation_date"])
    high_risk_ids = set(
        clean_equipment.sample(n=12, random_state=RANDOM_SEED + 7)["equipment_id"].tolist()
    )

    rows: list[dict[str, object]] = []
    failure_id = 1
    for _, asset in clean_equipment.iterrows():
        equipment_type = str(asset["equipment_type"])
        age_years = max((START_DATE - asset["installation_date"]).days / 365.25, 0.5)
        location_factor = {
            "Plant A - North": 1.0,
            "Plant B - South": 1.1,
            "Plant C - East": 1.25,
            "Plant D - West": 0.95,
        }.get(str(asset["plant_location"]).title().replace("-", " - "), 1.0)
        type_factor = {
            "Boiler": 1.25,
            "Compressor": 1.18,
            "Injection Molder": 1.15,
            "Generator": 1.05,
        }.get(equipment_type, 0.95)
        high_risk = asset["equipment_id"] in high_risk_ids
        annual_rate = (0.55 + age_years * 0.06) * location_factor * type_factor
        if high_risk:
            annual_rate *= 1.9
        failure_count = int(rng.poisson(annual_rate * 2))
        failure_count = min(max(failure_count, 0), 7)

        chosen_dates: list[datetime] = []
        for _ in range(failure_count):
            if high_risk and chosen_dates and rng.random() < 0.35:
                base_date = random.choice(chosen_dates)
                new_date = base_date + timedelta(days=int(rng.integers(21, 91)))
                if new_date > END_DATE:
                    new_date = base_date - timedelta(days=int(rng.integers(21, 91)))
            else:
                new_date = START_DATE + timedelta(
                    days=int(rng.integers(0, (END_DATE - START_DATE).days + 1))
                )
            if START_DATE <= new_date <= END_DATE:
                chosen_dates.append(new_date)

        for failure_date in sorted(chosen_dates):
            severity = severity_for_equipment(equipment_type, high_risk)
            downtime_low, downtime_high = SEVERITY_DOWNTIME[severity]
            downtime_hours = round(float(rng.uniform(downtime_low, downtime_high)), 1)
            rows.append(
                {
                    "failure_id": f"F-{failure_id:05d}",
                    "equipment_id": asset["equipment_id"],
                    "failure_date": failure_date.strftime("%Y-%m-%d"),
                    "failure_type": random.choice(FAILURE_TYPES_BY_EQUIPMENT[equipment_type]),
                    "severity": severity,
                    "downtime_hours": downtime_hours,
                }
            )
            failure_id += 1

    failures = pd.DataFrame(rows)

    # Add one invalid relationship and one duplicate for validation practice.
    if not failures.empty:
        invalid = failures.iloc[[0]].copy()
        invalid.loc[:, "failure_id"] = "F-99999"
        invalid.loc[:, "equipment_id"] = "EQ-999"
        failures = pd.concat([failures, invalid, failures.iloc[[3]]], ignore_index=True)
    return failures


def create_maintenance(equipment: pd.DataFrame, failures: pd.DataFrame) -> pd.DataFrame:
    """Create preventive and corrective maintenance events."""
    clean_equipment = equipment.drop_duplicates(subset=["equipment_id"]).copy()
    valid_failures = failures[failures["equipment_id"].isin(clean_equipment["equipment_id"])].copy()

    rows: list[dict[str, object]] = []
    maintenance_id = 1
    teams = ["Team Alpha", "Team Beta", "Team Gamma", "Team Delta"]

    for _, asset in clean_equipment.iterrows():
        equipment_id = asset["equipment_id"]
        equipment_type = asset["equipment_type"]
        interval_days = int(rng.choice([60, 75, 90, 120], p=[0.15, 0.20, 0.45, 0.20]))
        maintenance_date = START_DATE + timedelta(days=int(rng.integers(0, 45)))

        while maintenance_date <= END_DATE:
            maintenance_type = str(weighted_choice(["Preventive", "Inspection"], [0.72, 0.28], 1)[0])
            duration = round(float(rng.uniform(1.0, 6.0)), 1)
            if equipment_type in {"Boiler", "Compressor", "Injection Molder"}:
                duration += round(float(rng.uniform(0.5, 2.5)), 1)
            cost = round(float(duration * rng.uniform(180, 520)), 2)
            rows.append(
                {
                    "maintenance_id": f"M-{maintenance_id:05d}",
                    "equipment_id": equipment_id,
                    "maintenance_date": maintenance_date.strftime("%Y-%m-%d"),
                    "maintenance_type": maintenance_type,
                    "maintenance_duration": duration,
                    "maintenance_cost": cost,
                    "technician_team": random.choice(teams),
                }
            )
            maintenance_id += 1
            maintenance_date += timedelta(days=interval_days + int(rng.integers(-8, 9)))

    for _, failure in valid_failures.iterrows():
        failure_date = datetime.strptime(str(failure["failure_date"]), "%Y-%m-%d")
        maintenance_date = failure_date + timedelta(days=int(rng.integers(0, 4)))
        severity = str(failure["severity"])
        downtime = float(failure["downtime_hours"])
        if severity in {"Major", "Critical"}:
            maintenance_type = str(weighted_choice(["Corrective", "Emergency"], [0.45, 0.55], 1)[0])
        else:
            maintenance_type = str(weighted_choice(["Corrective", "Inspection"], [0.76, 0.24], 1)[0])
        duration = round(max(0.8, downtime * float(rng.uniform(0.28, 0.85))), 1)
        cost_multiplier = {"Minor": 350, "Moderate": 520, "Major": 780, "Critical": 1150}[severity]
        cost = round(duration * float(rng.uniform(cost_multiplier * 0.7, cost_multiplier * 1.25)), 2)
        rows.append(
            {
                "maintenance_id": f"M-{maintenance_id:05d}",
                "equipment_id": failure["equipment_id"],
                "maintenance_date": maintenance_date.strftime("%Y-%m-%d"),
                "maintenance_type": maintenance_type,
                "maintenance_duration": duration,
                "maintenance_cost": cost,
                "technician_team": random.choice(teams),
            }
        )
        maintenance_id += 1

    maintenance = pd.DataFrame(rows)
    if not maintenance.empty:
        maintenance.loc[maintenance.sample(frac=0.015, random_state=12).index, "technician_team"] = np.nan
        invalid = maintenance.iloc[[0]].copy()
        invalid.loc[:, "maintenance_id"] = "M-99999"
        invalid.loc[:, "equipment_id"] = "EQ-404"
        maintenance = pd.concat([maintenance, invalid, maintenance.iloc[[5]]], ignore_index=True)
    return maintenance


def create_sensor_readings(equipment: pd.DataFrame, failures: pd.DataFrame) -> pd.DataFrame:
    """Create daily sensor readings with degradation and pre-failure stress patterns."""
    clean_equipment = equipment.drop_duplicates(subset=["equipment_id"]).copy()
    clean_equipment["installation_date"] = pd.to_datetime(clean_equipment["installation_date"])
    valid_failures = failures[failures["equipment_id"].isin(clean_equipment["equipment_id"])].copy()
    valid_failures["failure_date"] = pd.to_datetime(valid_failures["failure_date"])
    failure_lookup = {
        equipment_id: sorted(group["failure_date"].tolist())
        for equipment_id, group in valid_failures.groupby("equipment_id")
    }

    rows: list[dict[str, object]] = []
    date_range = pd.date_range(START_DATE, END_DATE, freq="D")
    for _, asset in clean_equipment.iterrows():
        equipment_id = str(asset["equipment_id"])
        equipment_type = str(asset["equipment_type"])
        profile = EQUIPMENT_PROFILE[equipment_type]
        installation_date = asset["installation_date"]
        age_years = max((START_DATE - installation_date).days / 365.25, 0.5)
        wear_factor = float(rng.gamma(shape=1.8, scale=0.35)) + age_years * 0.05
        daily_hours = float(rng.uniform(12.0, 23.0))
        starting_hours = max(age_years * 365.25 * daily_hours * float(rng.uniform(0.55, 0.88)), 500)
        location_adjustment = {
            "Plant A - North": {"temperature": 0.0, "pressure": 0.0},
            "Plant B - South": {"temperature": 2.5, "pressure": 3.0},
            "Plant C - East": {"temperature": 4.5, "pressure": 5.0},
            "Plant D - West": {"temperature": -1.0, "pressure": -2.0},
        }.get(str(asset["plant_location"]).title().replace("-", " - "), {"temperature": 0.0, "pressure": 0.0})

        for day_index, reading_date in enumerate(date_range):
            failure_pressure = 0.0
            for failure_date in failure_lookup.get(equipment_id, []):
                days_until_failure = (failure_date - reading_date).days
                if 0 <= days_until_failure <= 14:
                    failure_pressure = max(failure_pressure, (15 - days_until_failure) / 15)

            seasonal_temp = 2.0 * np.sin(2 * np.pi * reading_date.dayofyear / 365.25)
            shift_hour = int(rng.choice([6, 14, 22], p=[0.42, 0.36, 0.22]))
            timestamp = reading_date + pd.Timedelta(hours=shift_hour)
            temperature = (
                profile["temperature"]
                + location_adjustment["temperature"]
                + wear_factor * 2.2
                + seasonal_temp
                + rng.normal(0, 4.2)
                + failure_pressure * rng.uniform(8.0, 18.0)
            )
            vibration = (
                profile["vibration"]
                + wear_factor * 0.22
                + rng.normal(0, 0.45)
                + failure_pressure * rng.uniform(1.1, 2.9)
            )
            pressure = (
                profile["pressure"]
                + location_adjustment["pressure"]
                + rng.normal(0, profile["pressure"] * 0.05)
                + failure_pressure * rng.uniform(5.0, 22.0)
            )
            rotational_speed = (
                profile["rpm"]
                + rng.normal(0, profile["rpm"] * 0.025)
                - failure_pressure * rng.uniform(15.0, profile["rpm"] * 0.06)
            )
            operating_hours = starting_hours + day_index * daily_hours + rng.normal(0, 1.8)

            rows.append(
                {
                    "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                    "equipment_id": equipment_id,
                    "temperature": round(float(temperature), 2),
                    "vibration": round(max(float(vibration), 0.05), 3),
                    "pressure": round(max(float(pressure), 1.0), 2),
                    "rotational_speed": round(max(float(rotational_speed), 1.0), 1),
                    "operating_hours": round(max(float(operating_hours), 0.0), 1),
                }
            )

    sensors = pd.DataFrame(rows)

    # Meaningful extreme readings are kept for analysis and should be flagged later.
    extreme_idx = sensors.sample(frac=0.012, random_state=RANDOM_SEED).index
    sensors.loc[extreme_idx, "temperature"] = sensors.loc[extreme_idx, "temperature"] + rng.uniform(
        18, 42, len(extreme_idx)
    )
    sensors.loc[extreme_idx, "vibration"] = sensors.loc[extreme_idx, "vibration"] + rng.uniform(
        1.2, 4.8, len(extreme_idx)
    )

    missing_pressure_idx = sensors.sample(frac=0.008, random_state=17).index
    sensors.loc[missing_pressure_idx, "pressure"] = np.nan

    # Impossible readings are quality issues that the cleaning script will detect.
    impossible_idx = sensors.sample(n=40, random_state=91).index
    sensors.loc[impossible_idx[:10], "temperature"] = -99
    sensors.loc[impossible_idx[10:20], "vibration"] = -3
    sensors.loc[impossible_idx[20:30], "pressure"] = -25
    sensors.loc[impossible_idx[30:35], "rotational_speed"] = -500
    sensors.loc[impossible_idx[35:40], "operating_hours"] = -10

    invalid_rows = sensors.sample(n=6, random_state=33).copy()
    invalid_rows["equipment_id"] = "EQ-999"
    sensors = pd.concat([sensors, invalid_rows, sensors.iloc[[100, 101, 102]]], ignore_index=True)
    return sensors


def main() -> None:
    equipment = create_equipment()
    failures = create_failures(equipment)
    maintenance = create_maintenance(equipment, failures)
    sensors = create_sensor_readings(equipment, failures)

    equipment.to_csv(RAW_DIR / "equipment.csv", index=False)
    sensors.to_csv(RAW_DIR / "sensor_readings.csv", index=False)
    failures.to_csv(RAW_DIR / "failures.csv", index=False)
    maintenance.to_csv(RAW_DIR / "maintenance.csv", index=False)

    print("Sample data generated successfully.")
    print(f"Equipment rows: {len(equipment):,}")
    print(f"Sensor reading rows: {len(sensors):,}")
    print(f"Failure rows: {len(failures):,}")
    print(f"Maintenance rows: {len(maintenance):,}")


if __name__ == "__main__":
    main()

