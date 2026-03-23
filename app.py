from pathlib import Path
import re

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Hotel Operations Analytics Dashboard | Python + Streamlit",
    layout="wide",
)


DATA_FILE = Path(__file__).with_name("sample_hotel_data.csv")
REQUIRED_COLUMNS = [
    "booking_id",
    "booking_date",
    "check_in_date",
    "check_out_date",
    "property",
    "booking_channel",
    "room_type",
    "market_segment",
    "booking_status",
    "rooms_booked",
    "lead_time_days",
    "daily_rate",
    "total_revenue",
    "room_revenue",
    "fnb_revenue",
    "guest_satisfaction",
    "rooms_available",
]
NUMERIC_COLUMNS = [
    "rooms_booked",
    "lead_time_days",
    "daily_rate",
    "total_revenue",
    "room_revenue",
    "fnb_revenue",
    "guest_satisfaction",
    "rooms_available",
]
STATUS_LABELS = {
    "checked_out": "Checked Out",
    "checkedout": "Checked Out",
    "cancelled": "Cancelled",
    "canceled": "Cancelled",
    "no_show": "No Show",
    "noshow": "No Show",
    "in_house": "In House",
    "inhouse": "In House",
}
OCCUPIED_STATUSES = {"Checked Out", "In House"}


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def rename_columns(frame: pd.DataFrame) -> pd.DataFrame:
    synonyms = {
        "checkin_date": "check_in_date",
        "checkout_date": "check_out_date",
        "channel": "booking_channel",
        "status": "booking_status",
        "roomrate": "daily_rate",
        "bookingstatus": "booking_status",
    }
    renamed = {}
    for column in frame.columns:
        normalized = normalize_name(column)
        renamed[column] = synonyms.get(normalized, normalized)
    return frame.rename(columns=renamed)


def prepare_dataframe(frame: pd.DataFrame) -> pd.DataFrame:
    df = rename_columns(frame.copy())
    missing_columns = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing_columns:
        missing_text = ", ".join(missing_columns)
        raise ValueError(f"Missing required columns: {missing_text}")

    for column in ("booking_date", "check_in_date", "check_out_date"):
        df[column] = pd.to_datetime(df[column], errors="coerce")

    df[NUMERIC_COLUMNS] = df[NUMERIC_COLUMNS].apply(pd.to_numeric, errors="coerce")
    df["booking_id"] = df["booking_id"].astype(str)
    df["property"] = df["property"].astype(str).str.strip()
    df["booking_channel"] = df["booking_channel"].astype(str).str.strip()
    df["room_type"] = df["room_type"].astype(str).str.strip()
    df["market_segment"] = df["market_segment"].astype(str).str.strip()
    df["booking_status"] = (
        df["booking_status"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(lambda value: STATUS_LABELS.get(normalize_name(value), value.title()))
    )
    df["month"] = df["check_in_date"].dt.to_period("M").dt.to_timestamp()
    df["day_of_week"] = df["check_in_date"].dt.day_name()
    return df.sort_values(["check_in_date", "booking_id"]).reset_index(drop=True)


@st.cache_data
def load_demo_data() -> pd.DataFrame:
    return prepare_dataframe(pd.read_csv(DATA_FILE))


def load_uploaded_data(uploaded_file) -> pd.DataFrame:
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(uploaded_file)
    elif suffix in {".xlsx", ".xls"}:
        frame = pd.read_excel(uploaded_file)
    else:
        raise ValueError("Unsupported file type. Upload a CSV or Excel file.")
    return prepare_dataframe(frame)


def build_stay_frame(frame: pd.DataFrame) -> pd.DataFrame:
    occupied = frame[
        frame["booking_status"].isin(OCCUPIED_STATUSES)
        & (frame["rooms_booked"] > 0)
        & (frame["check_out_date"] > frame["check_in_date"])
    ].copy()
    rows = []

    for _, row in occupied.iterrows():
        nights = int((row["check_out_date"] - row["check_in_date"]).days)
        if nights <= 0:
            continue
        revenue_per_night = row["room_revenue"] / nights
        for stay_date in pd.date_range(row["check_in_date"], row["check_out_date"] - pd.Timedelta(days=1)):
            rows.append(
                {
                    "stay_date": stay_date,
                    "property": row["property"],
                    "occupied_rooms": row["rooms_booked"],
                    "rooms_available": row["rooms_available"],
                    "room_revenue": revenue_per_night,
                }
            )

    if not rows:
        return pd.DataFrame(
            columns=["stay_date", "property", "occupied_rooms", "rooms_available", "room_revenue"]
        )

    stay_frame = pd.DataFrame(rows)
    stay_frame["month"] = stay_frame["stay_date"].dt.to_period("M").dt.to_timestamp()
    return stay_frame


def format_currency(value: float) -> str:
    if pd.isna(value):
        return "N/A"
    return f"${value:,.0f}"


def format_pct(value: float) -> str:
    if pd.isna(value):
        return "N/A"
    return f"{value:.1f}%"


def build_management_notes(
    filtered_df: pd.DataFrame,
    revenue_by_channel: pd.DataFrame,
    cancellation_rate: float,
    no_show_rate: float,
    occupancy_rate: float,
    guest_satisfaction: float,
) -> list[str]:
    notes = []

    if occupancy_rate >= 80:
        notes.append("Occupancy is running strong. Review rate strategy and upsell opportunities on peak dates.")
    elif occupancy_rate < 65:
        notes.append("Occupancy is soft. Consider channel mix, local promotions, or demand stimulation tactics.")

    if cancellation_rate >= 15:
        notes.append("Cancellation activity is elevated. Booking policies and lead-time behavior need attention.")
    elif cancellation_rate <= 8:
        notes.append("Cancellation volume is controlled, which supports more stable revenue planning.")

    if no_show_rate >= 5:
        notes.append("No-show volume is material. Pre-arrival confirmations may reduce preventable revenue leakage.")

    if pd.notna(guest_satisfaction):
        if guest_satisfaction >= 4.5:
            notes.append("Guest satisfaction is a clear strength in the current slice of data.")
        elif guest_satisfaction < 4.2:
            notes.append("Guest satisfaction is below the ideal range. Service recovery and staffing patterns merit review.")

    if not revenue_by_channel.empty:
        top_channel = revenue_by_channel.iloc[0]
        notes.append(
            f"{top_channel['booking_channel']} is the top revenue channel for the selected period."
        )

    average_lead_time = filtered_df["lead_time_days"].mean()
    if pd.notna(average_lead_time):
        notes.append(f"Average booking lead time is {average_lead_time:.0f} days.")

    return notes[:5]


st.title("Hotel Operations Analytics Dashboard | Python + Streamlit")
st.caption(
    "Interactive hotel performance view covering bookings, revenue, occupancy, cancellations, and service quality."
)

with st.sidebar:
    st.header("Data Source")
    uploaded_file = st.file_uploader("Upload booking data", type=["csv", "xlsx", "xls"])
    st.caption("If you do not upload a file, the bundled sample dataset loads automatically.")
    st.download_button(
        label="Download sample CSV",
        data=DATA_FILE.read_bytes(),
        file_name="sample_hotel_data.csv",
        mime="text/csv",
    )

try:
    data = load_demo_data() if uploaded_file is None else load_uploaded_data(uploaded_file)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

min_date = data["check_in_date"].min().date()
max_date = data["check_in_date"].max().date()
properties = sorted(data["property"].dropna().unique())
channels = sorted(data["booking_channel"].dropna().unique())
room_types = sorted(data["room_type"].dropna().unique())
statuses = sorted(data["booking_status"].dropna().unique())

with st.sidebar:
    st.header("Filters")
    selected_dates = st.date_input(
        "Check-in date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )
    selected_properties = st.multiselect("Property", properties, default=properties)
    selected_channels = st.multiselect("Booking channel", channels, default=channels)
    selected_room_types = st.multiselect("Room type", room_types, default=room_types)
    selected_statuses = st.multiselect("Booking status", statuses, default=statuses)

if len(selected_dates) != 2:
    st.warning("Select both a start date and an end date.")
    st.stop()

start_date, end_date = selected_dates
filtered_df = data[
    data["property"].isin(selected_properties)
    & data["booking_channel"].isin(selected_channels)
    & data["room_type"].isin(selected_room_types)
    & data["booking_status"].isin(selected_statuses)
    & (data["check_in_date"].dt.date >= start_date)
    & (data["check_in_date"].dt.date <= end_date)
].copy()

if filtered_df.empty:
    st.warning("No records match the current filters.")
    st.stop()

stay_frame = build_stay_frame(filtered_df)
if not stay_frame.empty:
    stay_frame = stay_frame[
        (stay_frame["stay_date"].dt.date >= start_date)
        & (stay_frame["stay_date"].dt.date <= end_date)
    ].copy()

daily_occupancy = pd.DataFrame()
if not stay_frame.empty:
    daily_occupancy = (
        stay_frame.groupby(["stay_date", "property"], as_index=False)
        .agg(
            occupied_rooms=("occupied_rooms", "sum"),
            rooms_available=("rooms_available", "max"),
            room_revenue=("room_revenue", "sum"),
        )
        .sort_values(["stay_date", "property"])
    )
    daily_occupancy["occupancy_rate"] = np.where(
        daily_occupancy["rooms_available"] > 0,
        daily_occupancy["occupied_rooms"] / daily_occupancy["rooms_available"],
        np.nan,
    )
    daily_occupancy["adr"] = np.where(
        daily_occupancy["occupied_rooms"] > 0,
        daily_occupancy["room_revenue"] / daily_occupancy["occupied_rooms"],
        np.nan,
    )
    daily_occupancy["revpar"] = np.where(
        daily_occupancy["rooms_available"] > 0,
        daily_occupancy["room_revenue"] / daily_occupancy["rooms_available"],
        np.nan,
    )

total_bookings = filtered_df["booking_id"].nunique()
total_revenue = filtered_df["total_revenue"].sum()
cancelled_count = filtered_df["booking_status"].eq("Cancelled").sum()
no_show_count = filtered_df["booking_status"].eq("No Show").sum()
cancellation_rate = (cancelled_count / total_bookings) * 100 if total_bookings else np.nan
no_show_rate = (no_show_count / total_bookings) * 100 if total_bookings else np.nan
checked_out_df = filtered_df[filtered_df["booking_status"] == "Checked Out"]
guest_satisfaction = checked_out_df["guest_satisfaction"].mean()

if not daily_occupancy.empty:
    occupied_room_nights = daily_occupancy["occupied_rooms"].sum()
    available_room_nights = daily_occupancy["rooms_available"].sum()
    room_revenue = daily_occupancy["room_revenue"].sum()
    occupancy_rate = (occupied_room_nights / available_room_nights) * 100 if available_room_nights else np.nan
    adr = room_revenue / occupied_room_nights if occupied_room_nights else np.nan
    revpar = room_revenue / available_room_nights if available_room_nights else np.nan
else:
    occupancy_rate = np.nan
    adr = np.nan
    revpar = np.nan

metric_row_1 = st.columns(4)
metric_row_2 = st.columns(4)

metric_row_1[0].metric("Total Bookings", f"{total_bookings:,}")
metric_row_1[1].metric("Total Revenue", format_currency(total_revenue))
metric_row_1[2].metric("Occupancy Rate", format_pct(occupancy_rate))
metric_row_1[3].metric("ADR", format_currency(adr))

metric_row_2[0].metric("RevPAR", format_currency(revpar))
metric_row_2[1].metric("Cancellation Rate", format_pct(cancellation_rate))
metric_row_2[2].metric("No-Show Rate", format_pct(no_show_rate))
metric_row_2[3].metric(
    "Guest Satisfaction",
    "N/A" if pd.isna(guest_satisfaction) else f"{guest_satisfaction:.2f}/5",
)

revenue_source = filtered_df[filtered_df["total_revenue"] > 0].copy()
monthly_revenue = (
    revenue_source.groupby("month", as_index=False)["total_revenue"].sum().sort_values("month")
)
revenue_by_channel = (
    revenue_source.groupby("booking_channel", as_index=False)["total_revenue"]
    .sum()
    .sort_values("total_revenue", ascending=False)
)
room_type_counts = (
    filtered_df.groupby("room_type", as_index=False)["booking_id"]
    .count()
    .rename(columns={"booking_id": "bookings"})
    .sort_values("bookings", ascending=False)
)
status_distribution = (
    filtered_df.groupby("booking_status", as_index=False)["booking_id"]
    .count()
    .rename(columns={"booking_id": "bookings"})
    .sort_values("bookings", ascending=False)
)
sat_by_segment = (
    checked_out_df.groupby("market_segment", as_index=False)["guest_satisfaction"]
    .mean()
    .sort_values("guest_satisfaction", ascending=False)
)
day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
dow_volume = (
    filtered_df.groupby("day_of_week", as_index=False)
    .agg(bookings=("booking_id", "count"), revenue=("total_revenue", "sum"))
)
dow_volume["day_of_week"] = pd.Categorical(
    dow_volume["day_of_week"], categories=day_order, ordered=True
)
dow_volume = dow_volume.sort_values("day_of_week")

left1, right1 = st.columns(2)

with left1:
    if not monthly_revenue.empty:
        fig_revenue = px.line(
            monthly_revenue,
            x="month",
            y="total_revenue",
            markers=True,
            title="Monthly Revenue Trend",
            labels={"month": "Month", "total_revenue": "Revenue"},
        )
        st.plotly_chart(fig_revenue, use_container_width=True)
    else:
        st.info("Monthly revenue chart unavailable for the current filters.")

with right1:
    if not revenue_by_channel.empty:
        fig_channel = px.bar(
            revenue_by_channel,
            x="booking_channel",
            y="total_revenue",
            title="Revenue by Booking Channel",
            labels={"booking_channel": "Booking Channel", "total_revenue": "Revenue"},
        )
        st.plotly_chart(fig_channel, use_container_width=True)
    else:
        st.info("Revenue by booking channel is unavailable for the current filters.")

left2, right2 = st.columns(2)

with left2:
    if not room_type_counts.empty:
        fig_room_type = px.bar(
            room_type_counts,
            x="room_type",
            y="bookings",
            title="Bookings by Room Type",
            labels={"room_type": "Room Type", "bookings": "Bookings"},
        )
        st.plotly_chart(fig_room_type, use_container_width=True)
    else:
        st.info("Room type chart unavailable for the current filters.")

with right2:
    if not status_distribution.empty:
        fig_status = px.pie(
            status_distribution,
            names="booking_status",
            values="bookings",
            title="Booking Status Distribution",
        )
        st.plotly_chart(fig_status, use_container_width=True)
    else:
        st.info("Status distribution chart unavailable for the current filters.")

left3, right3 = st.columns(2)

with left3:
    if not daily_occupancy.empty:
        fig_occ = px.line(
            daily_occupancy,
            x="stay_date",
            y="occupancy_rate",
            color="property",
            markers=True,
            title="Occupancy Trend",
            labels={"stay_date": "Stay Date", "occupancy_rate": "Occupancy Rate"},
        )
        fig_occ.update_yaxes(tickformat=".0%")
        st.plotly_chart(fig_occ, use_container_width=True)
    else:
        st.info("Occupancy trend is unavailable for the current filters.")

with right3:
    if not sat_by_segment.empty:
        fig_sat = px.bar(
            sat_by_segment,
            x="market_segment",
            y="guest_satisfaction",
            title="Average Guest Satisfaction by Market Segment",
            labels={"market_segment": "Market Segment", "guest_satisfaction": "Avg Satisfaction"},
        )
        st.plotly_chart(fig_sat, use_container_width=True)
    else:
        st.info("Guest satisfaction chart unavailable for the current filters.")

left4, right4 = st.columns(2)

with left4:
    if not dow_volume.empty:
        fig_dow = px.bar(
            dow_volume,
            x="day_of_week",
            y="bookings",
            hover_data=["revenue"],
            title="Check-In Volume by Day of Week",
            labels={"day_of_week": "Day of Week", "bookings": "Bookings"},
        )
        st.plotly_chart(fig_dow, use_container_width=True)
    else:
        st.info("Check-in volume chart unavailable for the current filters.")

with right4:
    if filtered_df["lead_time_days"].notna().any():
        fig_lead = px.histogram(
            filtered_df,
            x="lead_time_days",
            nbins=25,
            title="Lead Time Distribution",
            labels={"lead_time_days": "Lead Time (Days)"},
        )
        st.plotly_chart(fig_lead, use_container_width=True)
    else:
        st.info("Lead time distribution unavailable for the current data.")

st.subheader("Management Notes")
for note in build_management_notes(
    filtered_df=filtered_df,
    revenue_by_channel=revenue_by_channel,
    cancellation_rate=cancellation_rate,
    no_show_rate=no_show_rate,
    occupancy_rate=occupancy_rate,
    guest_satisfaction=guest_satisfaction,
):
    st.write(f"- {note}")

st.subheader("Filtered Booking Data")
st.dataframe(filtered_df, use_container_width=True, hide_index=True)

csv_data = filtered_df.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download filtered data as CSV",
    data=csv_data,
    file_name="filtered_hotel_operations_data.csv",
    mime="text/csv",
)
