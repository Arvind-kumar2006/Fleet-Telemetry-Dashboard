"""Shared business logic for the VexarDrive Fleet Telemetry Analytics Dashboard.

This module is the single source of truth for data loading, cleaning,
filtering, KPI computation, and chart construction. ``driver_dashboard.py``
and ``vehicle_dashboard.py`` import from here so that no data-wrangling or
Plotly logic is duplicated across the two page modules.

All data is read from the ``data/`` folder next to this file, so the app
works regardless of the directory ``streamlit run`` is launched from, and
requires no code changes when handed the three project CSVs as-is:
``driver_features.csv``, ``vehicle_features.csv`` and ``master_dataset.csv``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent / "data"
DRIVER_FEATURES_PATH = DATA_DIR / "driver_features.csv"
VEHICLE_FEATURES_PATH = DATA_DIR / "vehicle_features.csv"
MASTER_DATASET_PATH = DATA_DIR / "master_dataset.csv"

# Semantic colours for risk/health tiers that are recognised in the data.
# Any category not found here automatically falls back to a qualitative
# palette in ``get_color_for_categories``, so the app never breaks if the
# underlying labels change.
_SEMANTIC_COLOR_MAP: Dict[str, str] = {
    "Very Low": "#1a9850",
    "Low": "#66bd63",
    "Medium": "#fdae61",
    "High": "#d73027",
    "Very High": "#a50026",
}


# --------------------------------------------------------------------------- #
# Data loading & cleaning
# --------------------------------------------------------------------------- #
def _dedupe_merge_columns(df: pd.DataFrame, suffix_x: str = "_x", suffix_y: str = "_y") -> pd.DataFrame:
    """Collapse duplicate ``<col>_x`` / ``<col>_y`` pairs left by a prior merge.

    ``vehicle_features.csv`` was produced by merging vehicle attributes twice,
    leaving identical ``_x``/``_y`` copies of columns such as ``Make_x`` and
    ``Make_y``. This keeps the ``_x`` value under the base column name and
    drops the redundant duplicate, so downstream code can refer to a single
    clean ``Make`` column regardless of how many such pairs exist.

    Args:
        df: The raw dataframe, possibly containing ``_x``/``_y`` column pairs.
        suffix_x: Suffix identifying the first copy of a duplicated column.
        suffix_y: Suffix identifying the second copy of a duplicated column.

    Returns:
        A copy of ``df`` with duplicate pairs collapsed into single columns.
    """
    df = df.copy()
    x_cols = [c for c in df.columns if c.endswith(suffix_x)]
    for x_col in x_cols:
        base = x_col[: -len(suffix_x)]
        y_col = f"{base}{suffix_y}"
        if y_col in df.columns:
            df[base] = df[x_col]
            df = df.drop(columns=[x_col, y_col])
    return df


@st.cache_data(show_spinner="Loading driver data...")
def load_driver_features(path: Union[str, Path] = DRIVER_FEATURES_PATH) -> pd.DataFrame:
    """Load and lightly clean ``driver_features.csv`` (one row per driver).

    Args:
        path: Path to the driver features CSV.

    Returns:
        Cleaned driver-level dataframe with parsed dates.
    """
    df = pd.read_csv(path)
    if "Date_Joined_Fleet" in df.columns:
        df["Date_Joined_Fleet"] = pd.to_datetime(df["Date_Joined_Fleet"], errors="coerce")
    return df


@st.cache_data(show_spinner="Loading vehicle data...")
def load_vehicle_features(path: Union[str, Path] = VEHICLE_FEATURES_PATH) -> pd.DataFrame:
    """Load, deduplicate, and lightly clean ``vehicle_features.csv``.

    Args:
        path: Path to the vehicle features CSV.

    Returns:
        Cleaned vehicle-level dataframe (one row per vehicle) with the
        merge-artifact ``_x``/``_y`` columns collapsed and dates parsed.
    """
    df = pd.read_csv(path)
    df = _dedupe_merge_columns(df)
    for col in ("Registration_Date", "Last_Service_Date"):
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce")
    return df


@st.cache_data(show_spinner="Loading trip-level data...")
def load_master_dataset(path: Union[str, Path] = MASTER_DATASET_PATH) -> pd.DataFrame:
    """Load and lightly clean ``master_dataset.csv`` (one row per trip).

    Args:
        path: Path to the master trip-level dataset CSV.

    Returns:
        Cleaned trip-level dataframe with parsed trip dates.
    """
    df = pd.read_csv(path)
    if "Trip_Date" in df.columns:
        df["Trip_Date"] = pd.to_datetime(df["Trip_Date"], errors="coerce")
    return df


# --------------------------------------------------------------------------- #
# KPI computation
# --------------------------------------------------------------------------- #
def get_driver_kpis(driver_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute headline KPIs for the Driver Behaviour dashboard.

    Args:
        driver_df: Filtered driver-level dataframe.

    Returns:
        Dictionary of KPI values consumed by the dashboard's metric cards.
    """
    if driver_df.empty:
        return {
            "total_drivers": 0,
            "avg_risk_score": 0.0,
            "highest_risk_driver": "N/A",
            "highest_risk_score": 0.0,
            "safest_driver": "N/A",
            "safest_driver_score": 0.0,
            "avg_speed": 0.0,
            "total_trips": 0,
        }
    highest_row = driver_df.loc[driver_df["Driver_Risk_Score"].idxmax()]
    safest_row = driver_df.loc[driver_df["Driver_Risk_Score"].idxmin()]
    return {
        "total_drivers": int(driver_df["Driver_ID"].nunique()),
        "avg_risk_score": float(driver_df["Driver_Risk_Score"].mean()),
        "highest_risk_driver": str(highest_row["Driver_Name"]),
        "highest_risk_score": float(highest_row["Driver_Risk_Score"]),
        "safest_driver": str(safest_row["Driver_Name"]),
        "safest_driver_score": float(safest_row["Driver_Risk_Score"]),
        "avg_speed": float(driver_df["Average_Speed"].mean()),
        "total_trips": int(driver_df["Total_Trips"].sum()),
    }


def get_most_severe_category(df: pd.DataFrame, category_col: str, score_col: str) -> str:
    """Identify the category label associated with the highest average score.

    Used to determine which tier (e.g. of ``Service_Risk``) represents the
    most severe condition purely from the data, instead of hardcoding a
    label such as "Critical" that may not match what is actually in the CSV.

    Args:
        df: Dataframe containing the category and score columns.
        category_col: Name of the categorical column (e.g. ``Service_Risk``).
        score_col: Name of the numeric severity column (e.g. ``Wear_Score``).

    Returns:
        The category label with the highest mean score, or ``"N/A"`` if empty.
    """
    if df.empty or category_col not in df.columns:
        return "N/A"
    means = df.groupby(category_col)[score_col].mean()
    return str(means.idxmax())


def get_vehicle_kpis(vehicle_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute headline KPIs for the Vehicle Health dashboard.

    Args:
        vehicle_df: Filtered vehicle-level dataframe.

    Returns:
        Dictionary of KPI values consumed by the dashboard's metric cards.
    """
    if vehicle_df.empty:
        return {
            "total_vehicles": 0,
            "avg_wear_score": 0.0,
            "critical_vehicles": 0,
            "critical_label": "N/A",
            "avg_stability": 0.0,
            "avg_sensor_noise": 0.0,
        }
    worst_category = get_most_severe_category(vehicle_df, "Service_Risk", "Wear_Score")
    critical_count = int((vehicle_df["Service_Risk"] == worst_category).sum())
    return {
        "total_vehicles": int(vehicle_df["Vehicle_ID"].nunique()),
        "avg_wear_score": float(vehicle_df["Wear_Score"].mean()),
        "critical_vehicles": critical_count,
        "critical_label": worst_category,
        "avg_stability": float(vehicle_df["Vehicle_Stability_Index"].mean()),
        "avg_sensor_noise": float(vehicle_df["Sensor_Noise_Score"].mean()),
    }


# --------------------------------------------------------------------------- #
# Filtering
# --------------------------------------------------------------------------- #
def filter_trips_by_date(
    master_df: pd.DataFrame, date_range: Tuple[pd.Timestamp, pd.Timestamp]
) -> pd.DataFrame:
    """Filter trip-level data to a ``Trip_Date`` range (inclusive).

    Args:
        master_df: Trip-level dataframe with a ``Trip_Date`` column.
        date_range: ``(start, end)`` timestamps, inclusive on both ends.

    Returns:
        Trips whose ``Trip_Date`` falls within ``date_range``.
    """
    start, end = date_range
    return master_df[master_df["Trip_Date"].between(start, end)]


def filter_driver_data(
    driver_df: pd.DataFrame,
    master_df: pd.DataFrame,
    drivers: Optional[List[str]] = None,
    risk_levels: Optional[List[str]] = None,
    vehicles: Optional[List[str]] = None,
    date_range: Optional[Tuple[pd.Timestamp, pd.Timestamp]] = None,
) -> pd.DataFrame:
    """Apply Driver / Risk Level / Vehicle / Date filters to driver-level data.

    The date filter operates on trip-level data: a driver is kept only if
    they logged at least one trip inside the selected date range.

    Args:
        driver_df: Driver-level dataframe to filter.
        master_df: Trip-level dataframe, used to resolve the date filter.
        drivers: Driver names to keep, or ``None``/empty for all.
        risk_levels: Risk levels to keep, or ``None``/empty for all.
        vehicles: Primary vehicle IDs to keep, or ``None``/empty for all.
        date_range: ``(start, end)`` trip-date window, or ``None`` for all.

    Returns:
        The filtered driver-level dataframe.
    """
    filtered = driver_df.copy()
    if drivers:
        filtered = filtered[filtered["Driver_Name"].isin(drivers)]
    if risk_levels:
        filtered = filtered[filtered["Risk_Level"].isin(risk_levels)]
    if vehicles:
        filtered = filtered[filtered["Primary_Vehicle_ID"].isin(vehicles)]
    if date_range:
        active_trips = filter_trips_by_date(master_df, date_range)
        filtered = filtered[filtered["Driver_ID"].isin(active_trips["Driver_ID"].unique())]
    return filtered


def filter_vehicle_data(
    vehicle_df: pd.DataFrame,
    vehicles: Optional[List[str]] = None,
    makes: Optional[List[str]] = None,
    year_range: Optional[Tuple[int, int]] = None,
    service_risk: Optional[List[str]] = None,
) -> pd.DataFrame:
    """Apply Vehicle / Manufacturer / Year / Health Status filters.

    Args:
        vehicle_df: Vehicle-level dataframe to filter.
        vehicles: Vehicle IDs to keep, or ``None``/empty for all.
        makes: Manufacturers to keep, or ``None``/empty for all.
        year_range: ``(min_year, max_year)`` inclusive, or ``None`` for all.
        service_risk: Health/service-risk tiers to keep, or ``None`` for all.

    Returns:
        The filtered vehicle-level dataframe.
    """
    filtered = vehicle_df.copy()
    if vehicles:
        filtered = filtered[filtered["Vehicle_ID"].isin(vehicles)]
    if makes:
        filtered = filtered[filtered["Make"].isin(makes)]
    if year_range:
        low, high = year_range
        filtered = filtered[filtered["Manufacture_Year"].between(low, high)]
    if service_risk:
        filtered = filtered[filtered["Service_Risk"].isin(service_risk)]
    return filtered


def compute_alert_threshold(series: pd.Series, quantile: float = 0.9) -> float:
    """Derive a data-driven alert threshold from an observed distribution.

    Mirrors the project's original "threshold discovery" approach (choosing
    cut-offs from percentiles of the data) rather than hardcoding a constant.

    Args:
        series: Numeric series to derive the threshold from.
        quantile: Quantile to use as the cut-off (default: 90th percentile).

    Returns:
        The threshold value, or ``0.0`` if ``series`` is empty.
    """
    if series.empty:
        return 0.0
    return float(series.quantile(quantile))


# --------------------------------------------------------------------------- #
# Chart building (Plotly)
# --------------------------------------------------------------------------- #
def get_color_for_categories(categories: Sequence[str]) -> Dict[str, str]:
    """Map category labels to a consistent colour across every chart.

    Recognised risk/health labels (Low/Medium/High/etc.) get a semantic
    colour; anything else falls back to a qualitative palette so the app
    keeps working even if the category set in the data changes.

    Args:
        categories: The distinct category labels to colour.

    Returns:
        Mapping of category label to a hex colour string.
    """
    palette = px.colors.qualitative.Set2
    colors: Dict[str, str] = {}
    fallback_i = 0
    for cat in categories:
        if cat in _SEMANTIC_COLOR_MAP:
            colors[cat] = _SEMANTIC_COLOR_MAP[cat]
        else:
            colors[cat] = palette[fallback_i % len(palette)]
            fallback_i += 1
    return colors


def make_donut_chart(df: pd.DataFrame, category_col: str, title: str) -> go.Figure:
    """Build a donut chart of category counts.

    Args:
        df: Source dataframe.
        category_col: Categorical column to count.
        title: Chart title.

    Returns:
        A Plotly figure.
    """
    counts = df[category_col].value_counts().reset_index()
    counts.columns = [category_col, "Count"]
    color_map = get_color_for_categories(counts[category_col].tolist())
    fig = px.pie(
        counts,
        names=category_col,
        values="Count",
        title=title,
        hole=0.55,
        color=category_col,
        color_discrete_map=color_map,
    )
    fig.update_traces(textinfo="label+percent")
    fig.update_layout(margin=dict(t=60, b=20, l=10, r=10), legend_title_text="")
    return fig


def make_ranking_bar(
    df: pd.DataFrame,
    label_col: str,
    value_col: str,
    title: str,
    top_n: int = 10,
    ascending: bool = False,
    color_col: Optional[str] = None,
) -> go.Figure:
    """Build a horizontal ranking bar chart of the top/bottom ``top_n`` rows.

    Args:
        df: Source dataframe.
        label_col: Column used for bar labels (y-axis).
        value_col: Numeric column to rank and plot (x-axis).
        title: Chart title.
        top_n: Number of rows to display.
        ascending: If True, ranks smallest-first instead of largest-first.
        color_col: Optional categorical column to colour bars by.

    Returns:
        A Plotly figure.
    """
    ranked = df.sort_values(value_col, ascending=ascending).head(top_n)
    ranked = ranked.sort_values(value_col, ascending=True)  # largest bar on top
    color_kwargs: Dict[str, Any] = {}
    if color_col and color_col in ranked.columns:
        color_map = get_color_for_categories(sorted(ranked[color_col].unique().tolist()))
        color_kwargs = dict(color=color_col, color_discrete_map=color_map)
    fig = px.bar(ranked, x=value_col, y=label_col, orientation="h", title=title, **color_kwargs)
    fig.update_layout(
        margin=dict(t=60, b=20, l=10, r=10),
        yaxis_title="",
        xaxis_title=value_col.replace("_", " "),
    )
    return fig


def make_histogram(
    df: pd.DataFrame,
    value_col: str,
    title: str,
    nbins: int = 20,
    color_col: Optional[str] = None,
) -> go.Figure:
    """Build a distribution histogram.

    Args:
        df: Source dataframe.
        value_col: Numeric column to bin.
        title: Chart title.
        nbins: Number of histogram bins.
        color_col: Optional categorical column to stack/colour by.

    Returns:
        A Plotly figure.
    """
    color_kwargs: Dict[str, Any] = {}
    if color_col and color_col in df.columns:
        color_map = get_color_for_categories(sorted(df[color_col].dropna().unique().tolist()))
        color_kwargs = dict(color=color_col, color_discrete_map=color_map)
    fig = px.histogram(df, x=value_col, nbins=nbins, title=title, **color_kwargs)
    fig.update_layout(margin=dict(t=60, b=20, l=10, r=10), bargap=0.05)
    return fig


def make_scatter(
    df: pd.DataFrame,
    x_col: str,
    y_col: str,
    title: str,
    color_col: Optional[str] = None,
    hover_name: Optional[str] = None,
) -> go.Figure:
    """Build a scatter plot, optionally coloured by a category.

    Args:
        df: Source dataframe.
        x_col: Column for the x-axis.
        y_col: Column for the y-axis.
        title: Chart title.
        color_col: Optional categorical column to colour points by.
        hover_name: Optional column used as the hover tooltip title.

    Returns:
        A Plotly figure.
    """
    color_kwargs: Dict[str, Any] = {}
    if color_col and color_col in df.columns:
        color_map = get_color_for_categories(sorted(df[color_col].dropna().unique().tolist()))
        color_kwargs = dict(color=color_col, color_discrete_map=color_map)
    fig = px.scatter(df, x=x_col, y=y_col, title=title, hover_name=hover_name, **color_kwargs)
    fig.update_layout(margin=dict(t=60, b=20, l=10, r=10))
    return fig


def make_trend_line(
    df: pd.DataFrame, date_col: str, value_col: str, title: str, agg: str = "mean"
) -> go.Figure:
    """Build a daily trend line chart aggregated by date.

    Args:
        df: Trip-level dataframe containing a date column.
        date_col: Name of the date column to group by (daily).
        value_col: Numeric column to aggregate per day.
        title: Chart title.
        agg: Aggregation function name (e.g. ``"mean"``, ``"sum"``, ``"count"``).

    Returns:
        A Plotly figure.
    """
    trend = df.groupby(pd.Grouper(key=date_col, freq="D"))[value_col].agg(agg).reset_index()
    fig = px.line(trend, x=date_col, y=value_col, title=title, markers=True)
    fig.update_layout(
        margin=dict(t=60, b=20, l=10, r=10), xaxis_title="Date", yaxis_title=value_col.replace("_", " ")
    )
    return fig


def make_category_agg_bar(
    df: pd.DataFrame, category_col: str, value_col: str, title: str, agg: str = "mean"
) -> go.Figure:
    """Build a bar chart of a value aggregated by category (e.g. manufacturer).

    Args:
        df: Source dataframe.
        category_col: Categorical column to group by.
        value_col: Numeric column to aggregate.
        title: Chart title.
        agg: Aggregation function name.

    Returns:
        A Plotly figure.
    """
    agg_df = (
        df.groupby(category_col)[value_col].agg(agg).reset_index().sort_values(value_col, ascending=False)
    )
    fig = px.bar(agg_df, x=category_col, y=value_col, title=title, color=category_col)
    fig.update_layout(
        margin=dict(t=60, b=20, l=10, r=10),
        showlegend=False,
        xaxis_title="",
        yaxis_title=value_col.replace("_", " "),
    )
    return fig


def make_behavior_breakdown(
    df: pd.DataFrame,
    label_col: str,
    rate_cols: List[str],
    title: str,
    top_n: int = 10,
    rank_col: str = "Driver_Risk_Score",
) -> go.Figure:
    """Build a grouped bar chart comparing multiple behaviour rates per driver.

    Args:
        df: Driver-level dataframe.
        label_col: Column used to label each group of bars (e.g. driver name).
        rate_cols: List of rate/behaviour columns to compare side by side.
        title: Chart title.
        top_n: Number of drivers to include, ranked by ``rank_col``.
        rank_col: Column used to select the top ``top_n`` drivers shown.

    Returns:
        A Plotly figure.
    """
    sort_col = rank_col if rank_col in df.columns else rate_cols[0]
    subset = df.nlargest(top_n, sort_col)[[label_col, *rate_cols]]
    melted = subset.melt(id_vars=label_col, value_vars=rate_cols, var_name="Metric", value_name="Rate")
    melted["Metric"] = melted["Metric"].str.replace("_", " ")
    fig = px.bar(melted, x=label_col, y="Rate", color="Metric", barmode="group", title=title)
    fig.update_layout(margin=dict(t=60, b=20, l=10, r=10), xaxis_title="", legend_title_text="")
    return fig


# --------------------------------------------------------------------------- #
# Export
# --------------------------------------------------------------------------- #
@st.cache_data
def convert_df_to_csv(df: pd.DataFrame) -> bytes:
    """Serialize a dataframe to UTF-8 CSV bytes for a Streamlit download button.

    Args:
        df: Dataframe to serialize.

    Returns:
        UTF-8 encoded CSV bytes.
    """
    return df.to_csv(index=False).encode("utf-8")