from simulation.SimulationState import SimulationState
from sqlalchemy import func
from database.crud import *
from database.models import Telemetry
from datetime import timedelta


def get_max_telemetry_time(db):
    return db.query(func.max(Telemetry.timestamp)).scalar() + timedelta(hours=1)


def update_to_one_hour(db, state: SimulationState):
    current_state = state.return_new_iter()
    if not current_state:
        return
    current_time = state.current_time
    telemetry = current_state["telemetry"]
    telemetry.rename(columns={'machineID': 'machine_id', "datetime": "timestamp"}, inplace=True)
    insert_telemetry(db, telemetry)

    failures = current_state["failures"]
    failures.rename(columns={'machineID': 'machine_id', "datetime": "timestamp", "failure": "failure_type"}, inplace=True)
    if not failures.empty:
        print("failure detected")
        insert_failure(db, failures)

    maintenance = current_state["maintenance"]
    maintenance.rename(columns={'machineID': 'machine_id', "datetime": "timestamp", "comp": "component"}, inplace=True)
    if not maintenance.empty:
        print("maint has done")
        insert_maint(db, maintenance)

    errors = current_state["errors"]
    errors.rename(columns={'machineID': 'machine_id', "datetime": "timestamp", "errorID": "error_code"}, inplace=True)
    if not errors.empty:
        print("handle errors")
        insert_error(db, errors)
    db.commit()
    return current_time


