# Healthcare Appointments Dashboard

An interactive Streamlit dashboard for exploring medical appointment no-show
patterns by age group, day of week, and clinic or location. Data is cleaned with
Pandas and summary rates are calculated with SQLite.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

Upload a CSV from the sidebar. The standard public medical no-show dataset is
supported, including `Age`, `AppointmentDay`, `No-show`, and `Neighbourhood`.
Headers are case-insensitive. Other accepted date/status fields include
`Appointment Date` / `appointment_date` and `missed`; for location, use
`Clinic`, `Neighborhood`, or `Location`. If no location column is present,
records are grouped under `Unspecified`.

The standard dataset marks missed appointments as `Yes` and attended
appointments as `No`. Invalid dates, ages outside 0-120, and unrecognized
attendance statuses are excluded. Patient identifiers are not displayed.

## Tests

```bash
python -m unittest
```