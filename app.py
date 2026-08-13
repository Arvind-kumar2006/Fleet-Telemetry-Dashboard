"""VexarDrive Fleet Telemetry Analytics Dashboard — entry point.

Handles page configuration and navigation only. All data logic lives in
``utils.py``; all page UI lives in ``driver_dashboard.py`` and
``vehicle_dashboard.py``.
"""

from __future__ import annotations

import streamlit as st

import driver_dashboard
import utils
import vehicle_dashboard

st.set_page_config(
    page_title="VexarDrive Fleet Telemetry Analytics",
    page_icon="🚦",
    layout="wide",
    initial_sidebar_state="expanded",
)

driver_df = utils.load_driver_features()
vehicle_df = utils.load_vehicle_features()
master_df = utils.load_master_dataset()

st.sidebar.title("🚦 VexarDrive Fleet")
page = st.sidebar.radio(
    "Navigate", ["Driver Behaviour", "Vehicle Health"], label_visibility="collapsed"
)
st.sidebar.divider()
st.sidebar.caption(
    f"Drivers: {driver_df['Driver_ID'].nunique()}  |  "
    f"Vehicles: {vehicle_df['Vehicle_ID'].nunique()}  |  "
    f"Trips: {len(master_df):,}"
)

if page == "Driver Behaviour":
    driver_dashboard.render(driver_df, master_df)
else:
    vehicle_dashboard.render(vehicle_df, master_df)