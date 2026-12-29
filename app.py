import pandas as pd
import streamlit as st

st.set_page_config(page_title="Healthcare Dashboard", page_icon="🏥", layout="wide")

@st.cache_data
def load_data():
    d = pd.read_csv("healthcare_data.csv", parse_dates=["booking_date", "appointment_date"])
    d["lead_days"] = (d["appointment_date"] - d["booking_date"]).dt.days
    d["month"] = d["appointment_date"].dt.to_period("M").astype(str)
    return d

df = load_data()

st.title("🏥 Healthcare Appointments Dashboard")

# ---------- Sidebar filters ----------
st.sidebar.header("Filters")

dept = st.sidebar.selectbox("Department", ["All"] + sorted(df["department"].dropna().unique()))

statuses = st.sidebar.multiselect(
    "Status", sorted(df["status"].unique()), default=sorted(df["status"].unique())
)

min_d, max_d = df["appointment_date"].min().date(), df["appointment_date"].max().date()
dates = st.sidebar.date_input("Appointment date range", (min_d, max_d), min_value=min_d, max_value=max_d)

max_lead = int(df["lead_days"].max())
lead = st.sidebar.slider("Booking lead time (days)", 0, max_lead, (0, max_lead))

top_n = st.sidebar.slider("Top N departments in chart", 1, df["department"].nunique(), 5)

# ---------- Apply filters ----------
view = df[df["status"].isin(statuses)]
view = view[view["lead_days"].between(lead[0], lead[1])]
if dept != "All":
    view = view[view["department"] == dept]
if isinstance(dates, tuple) and len(dates) == 2:
    view = view[view["appointment_date"].dt.date.between(dates[0], dates[1])]

# ---------- Metrics ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Appointments", len(view))
c2.metric("Patients", view["patient_id"].nunique())
c3.metric("Completed %", f"{(view['status'] == 'Completed').mean() * 100:.1f}%" if len(view) else "-")
c4.metric("No-Show %", f"{(view['status'] == 'No-Show').mean() * 100:.1f}%" if len(view) else "-")

if view.empty:
    st.warning("No data for these filters. Try widening them.")
    st.stop()

# ---------- Charts ----------
left, right = st.columns(2)
with left:
    st.subheader("Appointments by status")
    st.bar_chart(view["status"].value_counts())
with right:
    st.subheader(f"No-show rate by department (top {top_n})")
    rate = (
        df.groupby("department")["status"]
        .apply(lambda s: (s == "No-Show").mean() * 100)
        .sort_values(ascending=False)
        .head(top_n)
    )
    st.bar_chart(rate)

left2, right2 = st.columns(2)
with left2:
    st.subheader("Appointments per month")
    st.line_chart(view.groupby("month").size())
with right2:
    st.subheader("No-show rate by booking lead time")
    buckets = pd.cut(view["lead_days"], [-1, 3, 10, 20, 10_000],
                     labels=["0-3 days", "4-10 days", "11-20 days", "21+ days"])
    st.bar_chart(view.groupby(buckets, observed=True)["status"]
                 .apply(lambda s: (s == "No-Show").mean() * 100))

# ---------- Buttons ----------
if st.button("Show data table"):
    st.dataframe(view.drop(columns=["month"]), use_container_width=True)

st.download_button(
    "Download filtered data (CSV)",
    view.drop(columns=["month"]).to_csv(index=False),
    "filtered_data.csv",
    "text/csv",
)
