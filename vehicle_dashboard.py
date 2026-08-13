"""Vehicle Health Dashboard page.

Contains only Streamlit UI/layout code. All data loading, filtering, KPI
computation, and chart construction live in ``utils.py`` and are reused here.
"""

from __future__ import annotations

from typing import List, Tuple

import pandas as pd
import streamlit as st

import utils

_TABLE_COLS: List[str] = [
    "Vehicle_ID",
    "Make",
    "Model",
    "Manufacture_Year",
    "Vehicle_Age",
    "Wear_Score",
    "Service_Risk",
    "Vehicle_Stability_Index",
    "Sensor_Noise_Score",
    "Days_Since_Last_Service",
]
_ALERT_COLS: List[str] = [
    "Vehicle_ID",
    "Make",
    "Model",
    "Days_Since_Last_Service",
    "Wear_Score",
    "Service_Risk",
]


def _sidebar_filters(
    vehicle_df: pd.DataFrame,
) -> Tuple[List[str], List[str], List[str], List[str], Tuple[int, int]]:
    """Render sidebar filter widgets and return the selected filter values."""
    st.sidebar.header("Vehicle Filters")
    vehicles = st.sidebar.multiselect("Vehicle", sorted(vehicle_df["Vehicle_ID"].unique()))
    makes = st.sidebar.multiselect("Manufacturer", sorted(vehicle_df["Make"].unique()))
    models = st.sidebar.multiselect("Model", sorted(vehicle_df["Model"].unique()))
    service_risk = st.sidebar.multiselect("Health Status", sorted(vehicle_df["Service_Risk"].unique()))

    min_year = int(vehicle_df["Manufacture_Year"].min())
    max_year = int(vehicle_df["Manufacture_Year"].max())
    if min_year == max_year:
        year_range = (min_year, max_year)
        st.sidebar.caption(f"Manufacture Year: {min_year}")
    else:
        year_range = st.sidebar.slider("Manufacture Year", min_year, max_year, (min_year, max_year))

    return vehicles, makes, models, service_risk, year_range


def _render_kpis(kpis: dict) -> None:
    """Render the KPI metric cards row."""
    cols = st.columns(5)
    cols[0].metric("Total Vehicles", kpis["total_vehicles"])
    cols[1].metric("Avg Wear Score", f"{kpis['avg_wear_score']:.1f}")
    cols[2].metric(f"{kpis['critical_label']}-Risk Vehicles", kpis["critical_vehicles"])
    cols[3].metric("Avg Stability Index", f"{kpis['avg_stability']:.1f}")
    cols[4].metric("Avg Sensor Noise", f"{kpis['avg_sensor_noise']:.1f}")


def render(vehicle_df: pd.DataFrame, master_df: pd.DataFrame) -> None:  # noqa: ARG001
    """Render the full Vehicle Health dashboard page.

    Args:
        vehicle_df: Vehicle-level dataframe (one row per vehicle).
        master_df: Trip-level dataframe (accepted for a consistent page
            signature with the Driver dashboard; the current vehicle
            dataset carries no trip-level linkage to wear/health scores).
    """
    st.title("Vehicle Health Dashboard")
    st.caption("Fleet-wide vehicle wear, stability, and maintenance risk.")

    vehicles, makes, models, service_risk, year_range = _sidebar_filters(vehicle_df)
    filtered = utils.filter_vehicle_data(vehicle_df, vehicles, makes, year_range, service_risk)
    if models:
        filtered = filtered[filtered["Model"].isin(models)]

    if filtered.empty:
        st.warning("No vehicles match the selected filters. Try widening your filter selection.")
        return

    _render_kpis(utils.get_vehicle_kpis(filtered))
    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        chart = utils.make_donut_chart(filtered, "Service_Risk", "Health Category Split")
        st.plotly_chart(chart, use_container_width=True)
    with col2:
        chart = utils.make_histogram(
            filtered, "Wear_Score", "Wear Score Distribution", color_col="Service_Risk"
        )
        st.plotly_chart(chart, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        chart = utils.make_ranking_bar(
            filtered, "Vehicle_ID", "Wear_Score", "Vehicle Ranking by Wear Score", color_col="Service_Risk"
        )
        st.plotly_chart(chart, use_container_width=True)
    with col4:
        chart = utils.make_category_agg_bar(
            filtered, "Make", "Wear_Score", "Average Wear Score by Manufacturer"
        )
        st.plotly_chart(chart, use_container_width=True)

    col5, col6 = st.columns(2)
    with col5:
        chart = utils.make_scatter(
            filtered,
            "Sensor_Noise_Score",
            "Wear_Score",
            "Sensor Noise vs Wear Score",
            color_col="Service_Risk",
            hover_name="Vehicle_ID",
        )
        st.plotly_chart(chart, use_container_width=True)
    with col6:
        chart = utils.make_histogram(filtered, "Vehicle_Age", "Vehicle Age Distribution", nbins=10)
        st.plotly_chart(chart, use_container_width=True)

    st.plotly_chart(
        utils.make_ranking_bar(
            filtered, "Vehicle_ID", "Days_Since_Last_Service", "Vehicles Ranked by Days Since Last Service"
        ),
        use_container_width=True,
    )

    threshold = utils.compute_alert_threshold(filtered["Days_Since_Last_Service"], quantile=0.9)
    alerts = filtered[filtered["Days_Since_Last_Service"] >= threshold]
    st.subheader(f"Maintenance Alerts — top 10% by days since service (≥ {threshold:.0f} days)")
    if alerts.empty:
        st.info("No vehicles currently exceed the service alert threshold.")
    else:
        st.dataframe(
            alerts[_ALERT_COLS].sort_values("Days_Since_Last_Service", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

    st.subheader("Vehicle Ranking Table")
    st.dataframe(
        filtered[_TABLE_COLS].sort_values("Wear_Score", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download Filtered Vehicle Data (CSV)",
        data=utils.convert_df_to_csv(filtered),
        file_name="filtered_vehicle_data.csv",
        mime="text/csv",
    )