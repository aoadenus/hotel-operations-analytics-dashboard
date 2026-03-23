# Hotel Operations Analytics Dashboard

## Overview
I built this project to show how hotel operations data can be turned into practical business insight. The dashboard brings together bookings, revenue, occupancy, cancellations, no-shows, and guest satisfaction in one place so it is easier to see what is happening operationally and where management attention should go.

This is a Python + Streamlit project designed to feel like a real analytics product instead of a class script. It works with the included sample dataset out of the box, and it also supports uploaded CSV or Excel files.

## Why I Built This
I wanted a project that connects analytics, business systems, and operations in a way that feels relevant to real work. Hotel data is a strong use case because it blends revenue management, service quality, workflow pressure, and decision-making. That made it a good portfolio project for showing how I think about data in an operational business context.

## Features
- Upload hotel booking data from CSV or Excel
- Use the bundled sample dataset for demo purposes
- Track KPIs for total bookings, total revenue, occupancy rate, ADR, RevPAR, cancellation rate, no-show rate, and guest satisfaction
- Filter the dashboard by check-in date range, property, booking channel, room type, and booking status
- Explore charts for monthly revenue, channel performance, room type mix, booking status mix, occupancy trend, guest satisfaction by market segment, check-in volume by day of week, and lead-time distribution
- Export filtered records to CSV
- Review auto-generated management notes based on the selected data

## Tools and Technologies
- Python
- Streamlit
- pandas
- NumPy
- Plotly
- openpyxl

## Project Structure
```text
hotel-operations-analytics-dashboard/
|-- app.py
|-- requirements.txt
|-- README.md
|-- .gitignore
`-- sample_hotel_data.csv
```

## How to Run Locally
1. Open the project folder in VS Code.
2. Create a virtual environment:

```powershell
python -m venv .venv
```

3. Activate it:

```powershell
.venv\Scripts\activate
```

4. Install dependencies:

```powershell
pip install -r requirements.txt
```

5. Start the app:

```powershell
streamlit run app.py
```

## GitHub Setup
1. Create a new public GitHub repository named `hotel-operations-analytics-dashboard`.
2. In the VS Code terminal, run:

```powershell
git init
git add .
git commit -m "Initial commit - Hotel Operations Analytics Dashboard"
git branch -M main
git remote add origin https://github.com/<your-username>/hotel-operations-analytics-dashboard.git
git push -u origin main
```

3. Replace `<your-username>` with your actual GitHub username.

## Deployment Note
GitHub Pages does not run Streamlit apps directly because it only hosts static content. The practical setup is:

- GitHub repository for the source code
- Streamlit Community Cloud for the live dashboard
- GitHub Pages only if I want a separate static landing page for the project

To deploy the dashboard live, connect the repository to Streamlit Community Cloud and set `app.py` as the main file.

## Dataset Format
The app expects these columns:

- `booking_id`
- `booking_date`
- `check_in_date`
- `check_out_date`
- `property`
- `booking_channel`
- `room_type`
- `market_segment`
- `booking_status`
- `rooms_booked`
- `lead_time_days`
- `daily_rate`
- `total_revenue`
- `room_revenue`
- `fnb_revenue`
- `guest_satisfaction`
- `rooms_available`

## What This Project Demonstrates
- Building an interactive Python dashboard for a business use case
- Cleaning and analyzing operational data with pandas
- Translating raw records into KPIs and decision-ready visuals
- Connecting technical tools to business process and performance monitoring

## Future Improvements
- Forecasting for bookings and revenue
- Pricing and demand analysis
- SQL-backed storage instead of flat files
- Role-based views for operations, finance, and management users
- A separate static project page for GitHub Pages
