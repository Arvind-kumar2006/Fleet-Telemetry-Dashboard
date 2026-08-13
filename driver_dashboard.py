"""Driver Behaviour Dashboard page.

Contains only Streamlit UI/layout code. All data loading, filtering, KPI
computation, and chart construction live in ``utils.py`` and are reused here.
"""

from __future__ import annotations

from typing import List, Tuple

import pandas as pd
import streamlit as st

import utils

_BEHAVIOR_RATE_COLS: List[str] = [
    "Harsh_Braking_Rate",
    "Harsh_Acceleration_Rate",
    "Sharp_Turn_Rate",
    "Overspeed_Rate",
]
_TABLE_COLS: List[str] = [
    "Driver_ID",
    "Driver_Name",
    "Risk_Level",
    "Driver_Risk_Score",
    "Average_Speed",
    "Total_Trips",
    "Total_Harsh_Braking",
    "Total_Harsh_Acceleration",
    "Total_Overspeed",
    "Home_Hub",
]


def _sidebar_filters(
    driver_df: pd.DataFrame, master_df: pd.DataFrame
) -> Tuple[List[str], List[str], List[str], List[str], Tuple[pd.Timestamp, pd.Timestamp]]:
    """Render sidebar filter widgets and return the selected filter values."""
    st.sidebar.header("Driver Filters")
    drivers = st.sidebar.multiselect("Driver", sorted(driver_df["Driver_Name"].unique()))
    risk_levels = st.sidebar.multiselect("Risk Level", sorted(driver_df["Risk_Level"].unique()))
    vehicles = st.sidebar.multiselect(
        "Primary Vehicle", sorted(driver_df["Primary_Vehicle_ID"].unique())
    )
    hubs = st.sidebar.multiselect("Home Hub", sorted(driver_df["Home_Hub"].unique()))

    min_date = master_df["Trip_Date"].min().date()
    max_date = master_df["Trip_Date"].max().date()
    raw_dates = st.sidebar.date_input(
        "Trip Date Range", value=(min_date, max_date), min_value=min_date, max_value=max_date
    )
    if isinstance(raw_dates, (list, tuple)) and len(raw_dates) == 2:
        date_range = (pd.Timestamp(raw_dates[0]), pd.Timestamp(raw_dates[1]))
    else:
        date_range = (pd.Timestamp(min_date), pd.Timestamp(max_date))

    return drivers, risk_levels, vehicles, hubs, date_range


def _render_kpis(kpis: dict) -> None:
    """Render the KPI metric cards row."""
    cols = st.columns(6)
    cols[0].metric("Total Drivers", kpis["total_drivers"])
    cols[1].metric("Avg Risk Score", f"{kpis['avg_risk_score']:.1f}")
    cols[2].metric(
        "Highest Risk Driver",
        kpis["highest_risk_driver"],
        f"Score {kpis['highest_risk_score']:.1f}",
        delta_color="off",
    )
    cols[3].metric(
        "Safest Driver",
        kpis["safest_driver"],
        f"Score {kpis['safest_driver_score']:.1f}",
        delta_color="off",
    )
    cols[4].metric("Avg Speed", f"{kpis['avg_speed']:.1f} km/h")
    cols[5].metric("Total Trips", kpis["total_trips"])


def render(driver_df: pd.DataFrame, master_df: pd.DataFrame) -> None:
    """Render the full Driver Behaviour dashboard page.

    Args:
        driver_df: Driver-level dataframe (one row per driver).
        master_df: Trip-level dataframe, used for date filtering and trends.
    """
    st.title("Driver Behaviour Dashboard")
    st.caption("Fleet-wide driving behaviour, risk scoring, and trends.")

    drivers, risk_levels, vehicles, hubs, date_range = _sidebar_filters(driver_df, master_df)
    filtered = utils.filter_driver_data(driver_df, master_df, drivers, risk_levels, vehicles, date_range)
    if hubs:
        filtered = filtered[filtered["Home_Hub"].isin(hubs)]

    if filtered.empty:
        st.warning("No drivers match the selected filters. Try widening your filter selection.")
        return

    _render_kpis(utils.get_driver_kpis(filtered))
    st.divider()

    col1, col2 = st.columns(2)
    with col1:
        chart = utils.make_donut_chart(filtered, "Risk_Level", "Risk Category Split")
        st.plotly_chart(chart, use_container_width=True)
    with col2:
        chart = utils.make_histogram(
            filtered, "Driver_Risk_Score", "Risk Score Distribution", color_col="Risk_Level"
        )
        st.plotly_chart(chart, use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        chart = utils.make_ranking_bar(
            filtered, "Driver_Name", "Driver_Risk_Score", "Top Drivers by Risk Score", color_col="Risk_Level"
        )
        st.plotly_chart(chart, use_container_width=True)
    with col4:
        chart = utils.make_scatter(
            filtered,
            "Average_Speed",
            "Driver_Risk_Score",
            "Average Speed vs Risk Score",
            color_col="Risk_Level",
            hover_name="Driver_Name",
        )
        st.plotly_chart(chart, use_container_width=True)

    st.plotly_chart(
        utils.make_behavior_breakdown(
            filtered, "Driver_Name", _BEHAVIOR_RATE_COLS, "Behaviour Breakdown — Top 10 Highest-Risk Drivers"
        ),
        use_container_width=True,
    )

    trend_trips = utils.filter_trips_by_date(master_df, date_range)
    trend_trips = trend_trips[trend_trips["Driver_ID"].isin(filtered["Driver_ID"])]
    if not trend_trips.empty:
        st.plotly_chart(
            utils.make_trend_line(trend_trips, "Trip_Date", "Average_Speed", "Average Speed Trend Over Time"),
            use_container_width=True,
        )

    st.subheader("Driver Ranking Table")
    st.dataframe(
        filtered[_TABLE_COLS].sort_values("Driver_Risk_Score", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download Filtered Driver Data (CSV)",
        data=utils.convert_df_to_csv(filtered),
        file_name="filtered_driver_data.csv",
        mime="text/csv",
    )