import logging
logging.basicConfig(level=logging.INFO)

import pandas as pd

from database.db import SessionLocal
from database.models import (
    Machine,
    Telemetry,
    Failure,
    Maintenance,
    ErrorEvent
)

def load_machines(path: str):
    df = pd.read_csv(path)

    db = SessionLocal()

    for _, row in df.iterrows():
        obj = Machine(
            machine_id=row["machineID"],
            model_type=row["model"],
            age=row["age"]
        )
        db.merge(obj)

    db.commit()
    db.close()


def load_telemetry(path: str):
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["datetime"])

    db = SessionLocal()

    for _, row in df.iterrows():
        obj = Telemetry(
            timestamp=row["datetime"],
            machine_id=row["machineID"],
            volt=row["volt"],
            rotate=row["rotate"],
            pressure=row["pressure"],
            vibration=row["vibration"]
        )
        db.add(obj)

    db.commit()
    db.close()


def load_failures(path: str):
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["datetime"])

    db = SessionLocal()

    for _, row in df.iterrows():
        obj = Failure(
            timestamp=row["datetime"],
            machine_id=row["machineID"],
            failure_type=row["failure"]
        )
        db.add(obj)

    db.commit()
    db.close()


def load_maintenance(path: str):
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["datetime"])

    db = SessionLocal()

    for _, row in df.iterrows():
        obj = Maintenance(
            timestamp=row["datetime"],
            machine_id=row["machineID"],
            component=row["comp"]
        )
        db.add(obj)

    db.commit()
    db.close()


def load_errors(path: str):
    df = pd.read_csv(path)
    df["datetime"] = pd.to_datetime(df["datetime"])

    db = SessionLocal()

    for _, row in df.iterrows():
        obj = ErrorEvent(
            timestamp=row["datetime"],
            machine_id=row["machineID"],
            error_code=row["errorID"]
        )
        db.add(obj)

    db.commit()
    db.close()


from database.init_db import init_database
def run():
    init_database()

    load_machines("data/machines.csv")
    logging.info("machines loaded")
    load_telemetry("data/train/telemetry.csv")
    logging.info("telemetry loaded")
    load_failures("data/train/failures.csv")
    logging.info("failures loaded")
    load_maintenance("data/train/maint.csv")
    logging.info("maint loaded")
    load_errors("data/train/errors.csv")
    logging.info("errors loaded")


if __name__ == "__main__":
    run()