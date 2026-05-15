from database.db import SessionLocal
from database.models import (
    Machine,
    Telemetry,
    Failure,
    Maintenance,
    ErrorEvent
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_machine(db, machine_data):
    machine = Machine(
        machine_id=machine_data["machine_id"],
        model_type=machine_data["model_type"],
        age=machine_data["age"],
        status="online"
    )

    db.add(machine)
    return machine


def insert_telemetry(db, telemetry_data):
    for _, row in telemetry_data.iterrows():
        telemetry = Telemetry(
            timestamp=row["timestamp"],
            machine_id=row["machine_id"],
            volt=row["volt"],
            rotate=row["rotate"],
            pressure=row["pressure"],
            vibration=row["vibration"]
        )

        db.add(telemetry)
    return telemetry


def insert_failure(db, failure_data):
    for _, row in failure_data.iterrows():
        failure = Failure(
            timestamp=row["timestamp"],
            machine_id=row["machine_id"],
            failure_type=row["failure_type"],
        )

        db.add(failure)
    return failure


def insert_maint(db, main_data):
    for _, row in main_data.iterrows():
        maint = Maintenance(
            timestamp=row["timestamp"],
            machine_id=row["machine_id"],
            component=row["component"],
        )

        db.add(maint)
    return maint


def insert_error(db, error_data):
    for _, row in error_data.iterrows():
        maint = ErrorEvent(
            timestamp=row["timestamp"],
            machine_id=row["machine_id"],
            error_code=row["error_code"],
        )

        db.add(maint)
    return maint