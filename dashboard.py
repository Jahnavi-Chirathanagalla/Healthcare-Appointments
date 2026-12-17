"""Data cleaning and SQL analysis for the healthcare appointments dashboard."""

import sqlite3
import re

import pandas as pd


_COLUMN_ALIASES = {
    "age": {"age"},
    "appointment_date": {"appointmentday", "appointmentdate", "appointment_date"},
    "no_show": {"noshow", "no_show", "missed", "missedappointment"},
    "clinic": {"clinic", "clinicname", "neighbourhood", "neighborhood", "location"},
}
_NO_SHOW_VALUES = {
    "yes": 1,
    "y": 1,
    "true": 1,
    "1": 1,
    "missed": 1,
    "no": 0,
    "n": 0,
    "false": 0,
    "0": 0,
    "attended": 0,
}
AGE_GROUPS = ["0-17", "18-29", "30-44", "45-59", "60-74", "75+"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def clean_appointments(data: pd.DataFrame) -> pd.DataFrame:
    """Normalize common public-dataset headers and discard unusable records."""
    data = data.copy()
    normalized_headers = {
        re.sub(r"[^a-z0-9]", "", str(column).lower()): column
        for column in data.columns
    }
    rename = {}
    for canonical, aliases in _COLUMN_ALIASES.items():
        source = next(
            (normalized_headers[alias] for alias in aliases if alias in normalized_headers),
            None,
        )
        if source is not None:
            rename[source] = canonical
    data = data.rename(columns=rename)

    required = {"age", "appointment_date", "no_show"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(
            "Missing required columns: "
            + ", ".join(sorted(missing))
            + ". Required fields are Age, AppointmentDay, and No-show."
        )

    if "clinic" not in data.columns:
        data["clinic"] = "Unspecified"
    data["age"] = pd.to_numeric(data["age"], errors="coerce")
    data["appointment_date"] = pd.to_datetime(
        data["appointment_date"], errors="coerce", dayfirst=True
    )
    statuses = data["no_show"].astype("string").str.strip().str.lower()
    data["no_show"] = statuses.map(_NO_SHOW_VALUES)
    data["clinic"] = data["clinic"].astype("string").str.strip().replace("", pd.NA)
    data["clinic"] = data["clinic"].fillna("Unknown")
    data = data[["age", "appointment_date", "no_show", "clinic"]]

    data = data.dropna(subset=["age", "appointment_date", "no_show"])
    data = data[data["age"].between(0, 120)].copy()
    data["age"] = data["age"].astype(int)
    data["no_show"] = data["no_show"].astype(int)
    data["age_group"] = pd.cut(
        data["age"],
        bins=[-1, 17, 29, 44, 59, 74, 120],
        labels=AGE_GROUPS,
    ).astype("string")
    data["day_of_week"] = data["appointment_date"].dt.day_name()
    return data.reset_index(drop=True)


def analyze_appointments(data: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Calculate dashboard metrics with SQLite over the selected records."""
    with sqlite3.connect(":memory:") as connection:
        data[["age", "age_group", "appointment_date", "day_of_week", "clinic", "no_show"]].to_sql(
            "appointments", connection, index=False
        )
        summary = pd.read_sql_query(
            """
            SELECT COUNT(*) AS appointments,
                   COALESCE(SUM(no_show), 0) AS no_shows,
                   COALESCE(AVG(no_show), 0) * 100 AS no_show_rate
            FROM appointments
            """,
            connection,
        )
        by_age = pd.read_sql_query(
            """
            SELECT age_group AS "group", COUNT(*) AS appointments,
                   AVG(no_show) * 100 AS no_show_rate
            FROM appointments
            GROUP BY age_group
            """,
            connection,
        )
        by_weekday = pd.read_sql_query(
            """
            SELECT day_of_week AS "group", COUNT(*) AS appointments,
                   AVG(no_show) * 100 AS no_show_rate
            FROM appointments
            GROUP BY day_of_week
            """,
            connection,
        )
        by_clinic = pd.read_sql_query(
            """
            SELECT clinic AS "group", COUNT(*) AS appointments,
                   AVG(no_show) * 100 AS no_show_rate
            FROM appointments
            GROUP BY clinic
            ORDER BY no_show_rate DESC, appointments DESC
            """,
            connection,
        )

    by_age["group"] = pd.Categorical(by_age["group"], AGE_GROUPS, ordered=True)
    by_age = by_age.sort_values("group")
    by_weekday["group"] = pd.Categorical(by_weekday["group"], WEEKDAYS, ordered=True)
    by_weekday = by_weekday.sort_values("group")
    return {
        "summary": summary,
        "age": by_age,
        "weekday": by_weekday,
        "clinic": by_clinic,
    }
