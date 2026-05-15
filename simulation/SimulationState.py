import pandas as pd


def read_sql_with_time(path):
    data = pd.read_csv(path)
    data["datetime"] = pd.to_datetime(
        data["datetime"]
    )
    return data


def get_current_event(current_time, df):
    return df[
        df["datetime"] == current_time
    ]


class SimulationState:

    def __init__(self, init_time):
        self.telemetry      = read_sql_with_time("data/test/telemetry.csv")
        self.failures       = read_sql_with_time("data/test/failures.csv")
        self.maintenance    = read_sql_with_time("data/test/maint.csv")
        self.errors         = read_sql_with_time("data/test/errors.csv")

        self.current_time = init_time
        self.max_time = self.telemetry["datetime"].max()
    
    def return_new_iter(self):
        telemetry = get_current_event(self.current_time, self.telemetry)
        failures = get_current_event(self.current_time, self.failures)
        maintenance = get_current_event(self.current_time, self.maintenance)
        errors = get_current_event(self.current_time, self.errors)

        self.current_time += pd.Timedelta(hours=1)

        if self.current_time > self.max_time:
            return None
        
        return {
            "telemetry": telemetry,
            "failures": failures,
            "maintenance": maintenance,
            "errors": errors,
        }

    
        