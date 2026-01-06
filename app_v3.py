import streamlit as st
import pandas as pd
import plotly.express as px

# ---------------------------------------------------
# Load Data
# ---------------------------------------------------
@st.cache_data
def load_data():
    closed_end = pd.read_csv(r"data/close_end_funds.csv", parse_dates=["Date"])
    open_end = pd.read_csv(r"data/Open_end_mf_modified.csv", parse_dates=["Date"])

    # Convert numerical columns
    closed_end["NAVMV"] = pd.to_numeric(closed_end["NAVMV"], errors="coerce")
    open_end["NAV/Unit"] = pd.to_numeric(open_end["NAV/Unit"], errors="coerce")

    return closed_end, open_end


closed_df, open_df = load_data()

# ---------------------------------------------------
# Sidebar
# ---------------------------------------------------
st.sidebar.header("Filters")

fund_choice = st.sidebar.radio(
    "Select Fund Category",
    ["All", "Close End", "Open End"]
)

# Unique filter values
close_amcs = sorted(closed_df["AMC"].dropna().unique())
open_managers = sorted(open_df["Fund Manager"].dropna().unique())
open_fund_types = sorted(open_df["FundType"].dropna().unique())

# For "All": Only those AMCs who have both Open and Close end
common_entities = sorted(set(close_amcs).intersection(open_managers))

selected_entity = None
selected_fundtypes = None

# ---------------- AMC / Fund Manager Filter ----------------
if fund_choice == "Close End":
    selected_entity = st.sidebar.selectbox(
        "Select AMC",
        close_amcs,
        index=None,
        placeholder="Search AMC..."
    )

elif fund_choice == "Open End":
    selected_entity = st.sidebar.selectbox(
        "Select Fund Manager",
        open_managers,
        index=None,
        placeholder="Search Fund Manager..."
    )

    # MULTI-SELECT FUND TYPE
    selected_fundtypes = st.sidebar.multiselect(
        "Select Fund Type (Multi-select allowed)",
        open_fund_types,
        default=open_fund_types,   # Show all by default
    )

else:  # ALL
    selected_entity = st.sidebar.selectbox(
        "Select AMC / Fund Manager (common)",
        common_entities,
        index=None,
        placeholder="Search..."
    )

# ---------------- Date Filter ----------------
min_date = min(closed_df["Date"].min(), open_df["Date"].min())
max_date = max(closed_df["Date"].max(), open_df["Date"].max())

date_range = st.sidebar.date_input(
    "Select Date Range",
    (min_date, max_date)
)
start_date, end_date = date_range

# ---------------------------------------------------
# Apply Filters
# ---------------------------------------------------
close_filtered = closed_df.copy()
open_filtered = open_df.copy()

# Entity filter
if selected_entity:
    if fund_choice in ["All", "Close End"]:
        close_filtered = close_filtered[close_filtered["AMC"] == selected_entity]
    if fund_choice in ["All", "Open End"]:
        open_filtered = open_filtered[open_filtered["Fund Manager"] == selected_entity]

# FundType filter (only for open end)
if fund_choice == "Open End" and selected_fundtypes:
    open_filtered = open_filtered[open_filtered["FundType"].isin(selected_fundtypes)]

# Date filter
close_filtered = close_filtered[
    (close_filtered["Date"] >= pd.to_datetime(start_date)) &
    (close_filtered["Date"] <= pd.to_datetime(end_date))
]

open_filtered = open_filtered[
    (open_filtered["Date"] >= pd.to_datetime(start_date)) &
    (open_filtered["Date"] <= pd.to_datetime(end_date))
]

# ---------------------------------------------------
# NAV Chart
# ---------------------------------------------------
st.header("NAV Chart Over Time")

if fund_choice in ["All", "Close End"] and not close_filtered.empty:
    fig1 = px.line(
        close_filtered,
        x="Date",
        y="NAVMV",
        color="Company Name",
        title="Closed-End Fund NAV (NAVMV)",
        markers=True
    )
    st.plotly_chart(fig1, use_container_width=True)

if fund_choice in ["All", "Open End"] and not open_filtered.empty:
    fig2 = px.line(
        open_filtered,
        x="Date",
        y="NAV/Unit",
        color="Fund Name",
        title="Open-End Fund NAV (NAV/Unit)",
        markers=True
    )
    st.plotly_chart(fig2, use_container_width=True)

# ---------------------------------------------------
# Weekly Return (Correct per-fund pct_change)
# ---------------------------------------------------
st.header("Weekly Percentage Change (Return)")

def add_weekly_return(df, value_col, group_col):
    df = df.copy()
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df.sort_values([group_col, "Date"])
    df["Weekly_Return"] = df.groupby(group_col)[value_col].pct_change() * 100
    df = df.dropna(subset=["Weekly_Return"])
    return df

# Closed-End Weekly Return
if fund_choice in ["All", "Close End"] and not close_filtered.empty:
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

# Open-End Weekly Return
if fund_choice in ["All", "Open End"] and not open_filtered.empty:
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
