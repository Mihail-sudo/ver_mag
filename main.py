import joblib
import streamlit as st
from model.model import model
from app.utils import build_realtime_dataset, risk_category, risk_circle
from database.db import SessionLocal
from simulation.Session import update_to_one_hour, get_max_telemetry_time
from simulation.SimulationState import SimulationState
import pandas as pd
from database.ingest import run as init_database
import shap
import matplotlib.pyplot as plt


def make_prediction_and_update_table(df):
    current_df = df
    feature_columns = joblib.load("model/feature_columns.pkl")

    X_live = current_df.reindex(
        columns=feature_columns,
        fill_value=0
    ).drop(columns=["timestamp", "machine_id", "target"])
    
    current_df["risk_score"] = (
        model.predict_proba(X_live)[:, 1]
    )

    current_df["risk_level"] = (
        current_df["risk_score"]
        .apply(risk_category)
    )
    return current_df


def get_machine_features(df, machine_id):
    feature_columns = joblib.load("model/feature_columns.pkl")
    row = df[df["machine_id"] == machine_id].iloc[0]
    x = pd.DataFrame([row])
    x = x.reindex(columns=feature_columns, fill_value=0)

    x = x.drop(columns=["target", "timestamp", "machine_id"], errors="ignore")
    return x.values # 31


def get_shap_values(x, explainer):
    shap_values = explainer.shap_values(x)
    return shap_values


if "app_initialized" not in st.session_state:
    # init_database()
    st.session_state.db = SessionLocal()
    max_telemetry_time = get_max_telemetry_time(st.session_state.db)
    st.session_state.simulation_state = SimulationState(max_telemetry_time)
    st.session_state.explainer = shap.TreeExplainer(model)
    # ==========================================
    # FIRST ITERATION
    # ==========================================
    st.session_state.current_time = update_to_one_hour(st.session_state.db, st.session_state.simulation_state)
    st.session_state.current_df = build_realtime_dataset(st.session_state.db, st.session_state.current_time)
    st.session_state.data_with_pred = make_prediction_and_update_table(st.session_state.current_df)
    st.session_state.selected_machine = None
    st.session_state.app_initialized = True

curr_time = st.session_state.current_time
db = st.session_state.db
state = st.session_state.simulation_state

# ------------------------------------------------------------------------------------------------
st.set_page_config(page_title="PdM СППР", layout="wide")

top = st.container()
left, _ = st.columns([1, 0.01])

# HEADER
# ------------------------------------------------------------------------------------------------
with top:
    # c1, c2, c3 = st.columns(3)
    c1, c3 = st.columns(2)
    if c1.button("+1 Hour"):
        new_time = update_to_one_hour(db, state)
        if new_time is not None:
            st.session_state.current_time = new_time
            st.session_state.current_df = build_realtime_dataset(db, new_time)
            st.session_state.data_with_pred = make_prediction_and_update_table(st.session_state.current_df)
        st.rerun()

    # if c2.button("Update predictions"):
        # st.session_state.data_with_pred = make_prediction_and_update_table(st.session_state.current_df)
    #     st.rerun()

    # c3.button("Reset")
    c3.metric("Simulation Time", curr_time.strftime("%Y-%m-%d %H:%M"))


# ------------------------------------------------------------------------------------------------
current_df = st.session_state.data_with_pred
with left:
    st.subheader("Machines")
    cols = st.columns(5)

    for idx, row in current_df.iterrows():
        col = cols[idx % 5]
        machine_id = int(row["machine_id"])
        risk = row["risk_score"]
        indicator = risk_circle(risk)

        with col:
            clicked = st.button(
                f"""
{indicator} Machine {machine_id}

{risk * 100:.2f}%
                """,
                key=f"machine_{machine_id}",
                use_container_width=True
            )

            if clicked:
                st.session_state.selected_machine = machine_id

# ------------------------------------------------------------------------------------------------

with st.sidebar:
    st.markdown(
        """
        <style>

        div[data-testid="column"] div.stVerticalBlock {
            overflow: visible !important;
        }

        .sticky-right-panel {
            position: sticky;
            top: 1rem;

            max-height: 90vh;
            overflow-y: auto;

            padding: 1rem;

            border-radius: 12px;
            background-color: #262730;
        }

        </style>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="sticky-right-panel">',
        unsafe_allow_html=True
    )


    machine_id = st.session_state.selected_machine
    if machine_id is not None:
        machine_data = current_df[
            current_df["machine_id"]
            == machine_id
        ].iloc[0]
        st.subheader(f"Machine {machine_id}")

        st.write("SHAP explanation")
        if st.session_state.get("selected_machine"):
            feature_columns = joblib.load("model/feature_columns.pkl")
            feature_columns.remove("target")
            feature_columns.remove("timestamp")
            feature_columns.remove("machine_id")

            x = get_machine_features(st.session_state.current_df, st.session_state.selected_machine)

            shap_values = st.session_state.explainer.shap_values(x)[0]

            st.subheader("SHAP Waterfall (Decision explanation)")

            fig1 = plt.figure()
            shap.plots.waterfall(
                shap.Explanation(
                    values=shap_values,
                    base_values=st.session_state.explainer.expected_value,
                    data=x[0],
                    feature_names=feature_columns
                ),
                show=False
            )
            st.pyplot(fig1, clear_figure=True)


            st.subheader("Top feature impact")
            fig2 = plt.figure()
            shap.plots.bar(
                shap.Explanation(
                    values=shap_values,
                    base_values=st.session_state.explainer.expected_value,
                    data=x[0],
                    feature_names=feature_columns
                ),
                show=False
            )
            st.pyplot(fig2, clear_figure=True)

        st.metric("Risk Score", str(round(machine_data["risk_score"] * 100, 2)) + "%")
        st.write("Telemetry")
        st.dataframe(
            pd.DataFrame({
                "metric": [
                    "volt",
                    "rotate",
                    "pressure",
                    "vibration"
                ],

                "value": [
                    machine_data["volt"],
                    machine_data["rotate"],
                    machine_data["pressure"],
                    machine_data["vibration"]
                ],

                "mean_3": [
                    machine_data["volt_mean_3"],
                    machine_data["rotate_mean_3"],
                    machine_data["pressure_mean_3"],
                    machine_data["vibration_mean_3"],
                ],

                "std_3": [
                    machine_data["volt_std_3"],
                    machine_data["rotate_std_3"],
                    machine_data["pressure_std_3"],
                    machine_data["vibration_std_3"],
                ]
            })
        )
        st.write("Maintenance")

        st.dataframe(
            pd.DataFrame({
                "component": [f"comp{i}" for i in range(1, 5)],

                "count_30d": [
                    machine_data["component_comp1_30d"],
                    machine_data["component_comp2_30d"],
                    machine_data["component_comp3_30d"],
                    machine_data["component_comp4_30d"],
                ]
            })
        )
        
        st.write("Errors 24h")
        st.dataframe(
            pd.DataFrame({
                "error": [f"error{i}" for i in range(1, 6)],

                "count": [
                    machine_data["error_code_error1_24h"],
                    machine_data["error_code_error2_24h"],
                    machine_data["error_code_error3_24h"],
                    machine_data["error_code_error4_24h"],
                    machine_data["error_code_error5_24h"],
                ]
            })
        )
    st.markdown(
        "</div>",
        unsafe_allow_html=True
    )

