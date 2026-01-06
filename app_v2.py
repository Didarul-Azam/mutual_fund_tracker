import streamlit as st
import pandas as pd
import plotly.express as px

# -----------------------------
# Load Data (Your version)
# -----------------------------
@st.cache_data
def load_data():
    closed_end = pd.read_csv(r"data\close_end_funds.csv", parse_dates=["Date"])
    open_end = pd.read_csv(r"data\Open_end_mf_modified.csv", parse_dates=["Date"])

    closed_end["NAVMV"] = pd.to_numeric(closed_end["NAVMV"], errors="coerce")
    open_end["NAV/Unit"] = pd.to_numeric(open_end["NAV/Unit"], errors="coerce")

    return closed_end, open_end

closed_df, open_df = load_data()

# -----------------------------
# Sidebar Filters
# -----------------------------
st.sidebar.header("Filters")

fund_type = st.sidebar.radio(
    "Select Fund Type",
    ["All", "Close End", "Open End"]
)

# Unique filter lists
close_amcs = set(closed_df["AMC"].dropna().unique())
open_managers = set(open_df["Fund Manager"].dropna().unique())
common_entities = sorted(list(close_amcs.intersection(open_managers)))

# Drop-down based on selection
selected_entity = None

if fund_type == "Close End":
    selected_entity = st.sidebar.selectbox(
        "Select AMC",
        sorted(list(close_amcs)),
        index=None,
        placeholder="Search AMC..."
    )

elif fund_type == "Open End":
    selected_entity = st.sidebar.selectbox(
        "Select Fund Manager",
        sorted(list(open_managers)),
        index=None,
        placeholder="Search Fund Manager..."
    )

else:  # ALL
    selected_entity = st.sidebar.selectbox(
        "Select AMC / Fund Manager (common)",
        common_entities,
        index=None,
        placeholder="Search..."
    )

# Date Filter
min_date = min(closed_df["Date"].min(), open_df["Date"].min())
max_date = max(closed_df["Date"].max(), open_df["Date"].max())

start_date, end_date = st.sidebar.date_input(
    "Select Date Range",
    value=[min_date, max_date],
    min_value=min_date,
    max_value=max_date
)

# -----------------------------
# Filter Data
# -----------------------------
close_filtered = closed_df.copy()
open_filtered = open_df.copy()

if selected_entity:
    if fund_type == "Close End":
        close_filtered = close_filtered[close_filtered["AMC"] == selected_entity]

    elif fund_type == "Open End":
        open_filtered = open_filtered[open_filtered["Fund Manager"] == selected_entity]

    else:  # ALL
        close_filtered = close_filtered[close_filtered["AMC"] == selected_entity]
        open_filtered = open_filtered[open_filtered["Fund Manager"] == selected_entity]

# Apply date range
close_filtered = close_filtered[
    (close_filtered["Date"] >= pd.to_datetime(start_date)) &
    (close_filtered["Date"] <= pd.to_datetime(end_date))
]
open_filtered = open_filtered[
    (open_filtered["Date"] >= pd.to_datetime(start_date)) &
    (open_filtered["Date"] <= pd.to_datetime(end_date))
]

# -----------------------------
# NAV Charts
# -----------------------------
st.header("NAV Trend")

if fund_type in ["All", "Close End"] and not close_filtered.empty:
    fig1 = px.line(
        close_filtered,
        x="Date",
        y="NAVMV",
        color="Company Name",
        title="Closed-End Fund NAVMV Trend",
        markers=True
    )
    st.plotly_chart(fig1, use_container_width=True)

if fund_type in ["All", "Open End"] and not open_filtered.empty:
    fig2 = px.line(
        open_filtered,
        x="Date",
        y="NAV/Unit",
        color="Fund Name",
        title="Open-End Fund NAV/Unit Trend",
        markers=True
    )
    st.plotly_chart(fig2, use_container_width=True)

# -----------------------------
# Weekly Returns (corrected)
# -----------------------------
st.header("Weekly Percentage Change (Return)")

def add_weekly_return(df, value_col, group_col):
    """
    Compute weekly pct_change (%) for each fund separately.
    df: DataFrame
    value_col: NAV column name (string)
    group_col: fund identifier column name (string) - e.g. "Company Name" or "Fund Name"
    """
    df = df.copy()
    # ensure numeric
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    # sort by group then date
    df = df.sort_values([group_col, "Date"])
    # compute pct_change per group
    df["Weekly_Return"] = df.groupby(group_col)[value_col].pct_change() * 100
    # optional: drop rows where Weekly_Return is NaN (first observation per fund)
    df = df.dropna(subset=["Weekly_Return"])
    return df

# Closed-end weekly returns
if fund_type in ["All", "Close End"] and not close_filtered.empty:
    # ensure the identifier column exists and is non-null
    close_filtered = close_filtered.dropna(subset=["Company Name", "Date", "NAVMV"])
    df_ret = add_weekly_return(close_filtered, "NAVMV", "Company Name")
    if not df_ret.empty:
        fig3 = px.line(
            df_ret,
            x="Date",
            y="Weekly_Return",
            color="Company Name",
            title="Closed-End Weekly Returns (%)",
            markers=True
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("Not enough Closed-End data to compute weekly returns.")

# Open-end weekly returns
if fund_type in ["All", "Open End"] and not open_filtered.empty:
    open_filtered = open_filtered.dropna(subset=["Fund Name", "Date", "NAV/Unit"])
    df_ret2 = add_weekly_return(open_filtered, "NAV/Unit", "Fund Name")
    if not df_ret2.empty:
        fig4 = px.line(
            df_ret2,
            x="Date",
            y="Weekly_Return",
            color="Fund Name",
            title="Open-End Weekly Returns (%)",
            markers=True
        )
        st.plotly_chart(fig4, use_container_width=True)
    else:
        st.info("Not enough Open-End data to compute weekly returns.")
