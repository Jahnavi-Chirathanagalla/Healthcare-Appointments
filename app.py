import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import analyze_appointments, clean_appointments


st.set_page_config(page_title="Healthcare Appointments Dashboard", page_icon="🏥", layout="wide")
st.title("Healthcare Appointments Dashboard")
st.caption("Explore appointment attendance patterns and no-show rates.")

uploaded_file = st.sidebar.file_uploader("Upload appointments CSV", type=["csv"])
if uploaded_file is None:
    st.info(
        "Upload a medical appointments CSV to get started. The standard public "
        "no-show dataset is supported; see the README for accepted columns."
    )
    st.stop()

try:
    appointments = clean_appointments(pd.read_csv(uploaded_file))
except (pd.errors.ParserError, UnicodeDecodeError, ValueError) as error:
    st.error(f"Could not load this file: {error}")
    st.stop()

if appointments.empty:
    st.warning("No valid appointment rows were found in this file.")
    st.stop()

st.sidebar.header("Filters")
clinics = sorted(appointments["clinic"].unique().tolist())
selected_clinics = st.sidebar.multiselect("Clinic / location", clinics, default=clinics)
age_min, age_max = int(appointments["age"].min()), int(appointments["age"].max())
selected_ages = st.sidebar.slider(
    "Patient age", min_value=age_min, max_value=age_max, value=(age_min, age_max)
)
date_min = appointments["appointment_date"].min().date()
date_max = appointments["appointment_date"].max().date()
selected_dates = st.sidebar.date_input(
    "Appointment date range", value=(date_min, date_max), min_value=date_min, max_value=date_max
)

if not isinstance(selected_dates, (tuple, list)) or len(selected_dates) != 2:
    st.warning("Select both a start and end date.")
    st.stop()

start_date, end_date = selected_dates
filtered = appointments[
    appointments["clinic"].isin(selected_clinics)
    & appointments["age"].between(selected_ages[0], selected_ages[1])
    & appointments["appointment_date"].dt.date.between(start_date, end_date)
]

if filtered.empty:
    st.warning("No appointments match the selected filters.")
    st.stop()

results = analyze_appointments(filtered)
summary = results["summary"].iloc[0]
first, second, third = st.columns(3)
first.metric("Appointments", f"{int(summary['appointments']):,}")
second.metric("No-shows", f"{int(summary['no_shows']):,}")
third.metric("No-show rate", f"{summary['no_show_rate']:.1f}%")

left, right = st.columns(2)
with left:
    st.subheader("No-show rate by age group")
    st.plotly_chart(
        px.bar(
            results["age"],
            x="group",
            y="no_show_rate",
            labels={"group": "Age group", "no_show_rate": "No-show rate (%)"},
            text_auto=".1f",
        ),
        use_container_width=True,
    )
with right:
    st.subheader("No-show rate by day of week")
    st.plotly_chart(
        px.bar(
            results["weekday"],
            x="group",
            y="no_show_rate",
            labels={"group": "Day", "no_show_rate": "No-show rate (%)"},
            text_auto=".1f",
        ),
        use_container_width=True,
    )

st.subheader("No-show rate by clinic / location")
st.plotly_chart(
    px.bar(
        results["clinic"].head(20),
        x="group",
        y="no_show_rate",
        labels={"group": "Clinic / location", "no_show_rate": "No-show rate (%)"},
        hover_data=["appointments"],
        text_auto=".1f",
    ),
    use_container_width=True,
)
st.caption(
    "No-show rates use missed appointments divided by all appointments. "
    "Patient identifiers are not displayed. For datasets without a clinic field, "
    "Neighbourhood / Neighborhood is used as the location."
)
