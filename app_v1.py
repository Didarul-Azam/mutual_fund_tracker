import streamlit as st
import pandas as pd
import plotly.express as px

# ===============================================================
#                         LOAD DATA
# ===============================================================

@st.cache_data
def load_data():
    closed_end = pd.read_csv(r"data\close_end_funds.csv", parse_dates=["Date"])
    open_end = pd.read_csv(r"data\Open_end_mf_modified.csv", parse_dates=["Date"])

    # Convert necessary columns to numeric
    closed_end["NAVMV"] = pd.to_numeric(closed_end["NAVMV"], errors="coerce")
    open_end["NAV/Unit"] = pd.to_numeric(open_end["NAV/Unit"], errors="coerce")

    return closed_end, open_end


closed_end, open_end = load_data()


# ===============================================================
#                     SIDEBAR FILTERS
# ===============================================================

st.sidebar.title("Filters")

fund_type = st.sidebar.selectbox(
    "Select Fund Type",
    ["All", "Closed End", "Open End"]
)

# Find AMCs present in both tables
common_fund_groups = sorted(
    set(closed_end["AMC"].unique())
    .intersection(set(open_end["Fund Manager"].unique()))
)

# Filter dropdowns
if fund_type == "Closed End":
    fund_filter = st.sidebar.multiselect(
        "Select AMC",
        options=sorted(closed_end["AMC"].unique()),
        default=None,
        placeholder="Search AMC..."
    )

elif fund_type == "Open End":
    fund_filter = st.sidebar.multiselect(
        "Select Fund Manager",
        options=sorted(open_end["Fund Manager"].unique()),
        default=None,
        placeholder="Search Fund Manager..."
    )

else:  # All
    fund_filter = st.sidebar.multiselect(
        "Select AMC / Fund Manager (common)",
        options=common_fund_groups,
        default=None,
        placeholder="Search AMC/FM..."
    )

# Auto assign default filter values if user selects nothing
if not fund_filter:
    if fund_type == "Closed End":
        fund_filter = sorted(closed_end["AMC"].unique())
    elif fund_type == "Open End":
        fund_filter = sorted(open_end["Fund Manager"].unique())
    else:
        fund_filter = common_fund_groups


# ------------------ Date Filter ------------------
min_date = min(closed_end["Date"].min(), open_end["Date"].min())
max_date = max(closed_end["Date"].max(), open_end["Date"].max())

start_date, end_date = st.sidebar.date_input(
    "Select Date Range",
    [min_date, max_date]
)


# ===============================================================
#                     FILTERED DATASETS
# ===============================================================

if fund_type in ["Closed End", "All"]:
    closed_filtered = closed_end[
        (closed_end["Date"] >= pd.to_datetime(start_date)) &
        (closed_end["Date"] <= pd.to_datetime(end_date)) &
        (closed_end["AMC"].isin(fund_filter))
    ]

if fund_type in ["Open End", "All"]:
    open_filtered = open_end[
        (open_end["Date"] >= pd.to_datetime(start_date)) &
        (open_end["Date"] <= pd.to_datetime(end_date)) &
        (open_end["Fund Manager"].isin(fund_filter))
    ]


# ===============================================================
#             WEEKLY RETURN CALCULATION FUNCTION
# ===============================================================

def compute_weekly_returns(df, date_col, value_col, group_col):
    df = df.copy()
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df[[date_col, group_col, value_col]].dropna()
    df = df.set_index(date_col)

    weekly = (
        df.groupby(group_col)[value_col]
        .resample("W")
        .mean()
        .reset_index()
        .sort_values([group_col, date_col])
    )

    weekly["Weekly Return (%)"] = (
        weekly.groupby(group_col)[value_col].pct_change() * 100
    )

    return weekly


# ===============================================================
#             CUMULATIVE RETURN CALCULATION FUNCTION
# ===============================================================

def compute_cumulative_returns(df, date_col, value_col, group_col):
    df = df.copy()
    df[value_col] = pd.to_numeric(df[value_col], errors="coerce")
    df = df[[date_col, group_col, value_col]].dropna()

    df = df.sort_values([group_col, date_col])

    # Normalize: (NAV / NAV_first) - 1
    df["Cumulative Return (%)"] = (
        df.groupby(group_col)[value_col].apply(lambda x: (x / x.iloc[0]) - 1) * 100
    ).reset_index(level=0, drop=True)

    return df


# ===============================================================
#                     DASHBOARD BODY
# ===============================================================

st.title("📈 Mutual Funds Dashboard (Bangladesh)")


# ===============================================================
#                         NAV LINE CHARTS
# ===============================================================

# ----- Closed End NAVMV -----
if fund_type in ["Closed End", "All"]:
    st.subheader("Closed End NAVMV Over Time")

    if not closed_filtered.empty:
        fig1 = px.line(
            closed_filtered,
            x="Date",
            y="NAVMV",
            color="Company Name",
        )
        st.plotly_chart(fig1, use_container_width=True)
    else:
        st.info("No Closed End data available.")

# ----- Open End NAV/Unit -----
if fund_type in ["Open End", "All"]:
    st.subheader("Open End NAV/Unit Over Time")

    if not open_filtered.empty:
        fig2 = px.line(
            open_filtered,
            x="Date",
            y="NAV/Unit",
            color="Fund Name",
        )
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No Open End data available.")


# --------------------------------
# Weekly Return Chart
# --------------------------------
st.header("Weekly Percentage Change (Return)")

def add_weekly_return(df, value_col):
    df = df.sort_values("Date")
    df["Weekly_Return"] = df[value_col].pct_change() * 100
    return df

if fund_type in ["All", "Close End"] and not close_filtered.empty:
    df_ret = add_weekly_return(close_filtered, "NAVMV")
    fig3 = px.line(
        df_ret,
        x="Date",
        y="Weekly_Return",
        color="Company Name",
        title="Closed-End Weekly Returns (%)",
        markers=True
    )
    st.plotly_chart(fig3, use_container_width=True)

if fund_type in ["All", "Open End"] and not open_filtered.empty:
    df_ret2 = add_weekly_return(open_filtered, "NAV/Unit")
    fig4 = px.line(
        df_ret2,
        x="Date",
        y="Weekly_Return",
        color="Fund Name",
        title="Open-End Weekly Returns (%)",
        markers=True
    )
    st.plotly_chart(fig4, use_container_width=True)
