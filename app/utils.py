from datetime import timedelta
import pandas as pd
from database.models import (
    Machine,
    Telemetry,
    Maintenance,
    ErrorEvent
)


def risk_circle(score):
    if score < 0.2:
        return "🔵"
    elif score < 0.4:
        return "🟢"
    elif score < 0.6:
        return "🟡"
    elif score < 0.8:
        return "🟠"
    return "🔴"


def risk_category(score):
    if score < 0.2:
        return "#00AA00"
    elif score < 0.4:
        return "#88CC00"
    elif score < 0.6:
        return "#FFCC00"
    elif score < 0.8:
        return "#FF8800"
    return "#CC0000"


def build_realtime_dataset(db, current_time):
    # LOAD ALL TABLES ONCE
    telemetry_border = (current_time - timedelta(hours=3))
    error_border = (current_time - timedelta(hours=24))
    maintenance_border = (current_time - timedelta(days=30))

    telemetry = pd.read_sql(
        db.query(Telemetry)
        .filter(
            Telemetry.timestamp >= telemetry_border,
            Telemetry.timestamp <= current_time
        )
        .statement,
        db.bind
    )

    maintenance = pd.read_sql(
        db.query(Maintenance)
        .filter(
            Maintenance.timestamp >= maintenance_border,
            Maintenance.timestamp <= current_time
        )
        .statement,
        db.bind
    )

    errors = pd.read_sql(
        db.query(ErrorEvent)
        .filter(
            ErrorEvent.timestamp >= error_border,
            ErrorEvent.timestamp <= current_time
        )
        .statement,
        db.bind
    )

    machines = pd.read_sql(
        db.query(Machine).statement,
        db.bind
    )

    # DATETIME CONVERSION
    telemetry["timestamp"] = pd.to_datetime(telemetry["timestamp"])
    maintenance["timestamp"] = pd.to_datetime(maintenance["timestamp"])
    errors["timestamp"] = pd.to_datetime(errors["timestamp"])

    # SORT
    telemetry = telemetry.sort_values(["machine_id", "timestamp"])
    errors = errors.sort_values(["machine_id", "timestamp"])
    maintenance = maintenance.sort_values(["machine_id", "timestamp"])

    # GROUPBY
    telemetry_groups = {k: v for k, v in telemetry.groupby("machine_id")}

    error_groups = {k: v for k, v in errors.groupby("machine_id")}

    maintenance_groups = {k: v for k, v in maintenance.groupby("machine_id")}
    # BUILD FEATURES
    rows = []
    for _, machine in machines.iterrows():
        machine_id = machine["machine_id"]
        # TELEMETRY
        if machine_id not in telemetry_groups:
            continue

        machine_telemetry = telemetry_groups[machine_id]
        latest = machine_telemetry.iloc[-1]

        row = {
            # BASE
            "timestamp": latest["timestamp"],

            "machine_id": machine_id,

            "age": machine["age"],

            # RAW TELEMETRY
            "volt": latest["volt"],
            "rotate": latest["rotate"],
            "pressure": latest["pressure"],
            "vibration": latest["vibration"],

            # ROLLING MEAN
            "volt_mean_3":
                machine_telemetry["volt"]
                .tail(3)
                .mean(),

            "rotate_mean_3":
                machine_telemetry["rotate"]
                .tail(3)
                .mean(),

            "pressure_mean_3":
                machine_telemetry["pressure"]
                .tail(3)
                .mean(),

            "vibration_mean_3":
                machine_telemetry["vibration"]
                .tail(3)
                .mean(),

            # ROLLING STD
            "volt_std_3":
                machine_telemetry["volt"]
                .tail(3)
                .std(),

            "rotate_std_3":
                machine_telemetry["rotate"]
                .tail(3)
                .std(),

            "pressure_std_3":
                machine_telemetry["pressure"]
                .tail(3)
                .std(),

            "vibration_std_3":
                machine_telemetry["vibration"]
                .tail(3)
                .std(),

            # MODEL OHE
            "model_type_model1": 0,
            "model_type_model2": 0,
            "model_type_model3": 0,
            "model_type_model4": 0,
            # ERROR OHE
            "error_code_error1": 0,
            "error_code_error2": 0,
            "error_code_error3": 0,
            "error_code_error4": 0,
            "error_code_error5": 0,
            # ERROR COUNTS 24h
            "error_code_error1_24h": 0,
            "error_code_error2_24h": 0,
            "error_code_error3_24h": 0,
            "error_code_error4_24h": 0,
            "error_code_error5_24h": 0,
            # MAINT COUNTS 30d
            "component_comp1_30d": 0,
            "component_comp2_30d": 0,
            "component_comp3_30d": 0,
            "component_comp4_30d": 0,
        }

        # MODEL OHE
        row[f"model_type_{machine['model_type']}"] = 1

        # ERRORS
        if machine_id in error_groups:
            machine_errors = error_groups[machine_id]
            latest_error = machine_errors.iloc[-1]["error_code"]
            row[f"error_code_{latest_error}"] = 1

            error_counts = (
                machine_errors["error_code"]
                .value_counts()
            )

            for error_code, count in error_counts.items():
                row[f"error_code_{error_code}_24h"] = count

        # MAINTENANCE
        if machine_id in maintenance_groups:
            machine_maintenance = maintenance_groups[machine_id]

            maintenance_counts = (
                machine_maintenance["component"]
                .value_counts()
            )

            for component, count in maintenance_counts.items():
                row[f"component_{component}_30d"] = count

        rows.append(row)

    result = pd.DataFrame(rows)

    std_cols = [
        "volt_std_3",
        "rotate_std_3",
        "pressure_std_3",
        "vibration_std_3"
    ]

    result[std_cols] = (
        result[std_cols]
        .fillna(0)
    )
    return result
