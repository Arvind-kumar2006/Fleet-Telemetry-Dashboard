# 🚗 Fleet Telemetry Analytics Dashboard

A complete Data Science project that analyzes fleet telemetry data to identify risky driving behavior and monitor vehicle health using Python, Power BI, and feature engineering.

---

# 📌 Project Overview

This project was developed as part of the **VexarDrive x Polaris Data Scientist Intern Assessment**.

The objective is to analyze one week of fleet telemetry data collected from delivery riders and build two business dashboards:

- Driver Behaviour Dashboard
- Vehicle Health Dashboard

The project follows a complete data science workflow:

- Data Cleaning
- Data Quality Validation
- Exploratory Data Analysis (EDA)
- Threshold Discovery
- Feature Engineering
- Driver Risk Scoring
- Vehicle Health Scoring
- Master Dataset Creation
- Interactive Dashboard Development

---

# 📂 Project Structure

```
Fleet-Telemetry-Dashboard/
│
├── data/
│   ├── master_dataset.csv
│   ├── driver_features.csv
│   └── vehicle_features.csv
│
├── preprocessing/
│   ├── data_cleaning.ipynb
│   ├── feature_engineering.ipynb
│   └── scoring.ipynb
│
├── dashboard/
│   └── Fleet_Dashboard.pbix
│
├── images/
│   ├── driver_dashboard.png
│   └── vehicle_dashboard.png
│
├── README.md
└── requirements.txt
```

---

# 📊 Dataset Description

The dataset contains four relational tables.

### Drivers

One record per driver.

Contains:

- Driver ID
- Driver Name
- Age
- Gender
- License Experience
- Home Hub
- Primary Vehicle

---

### Vehicles

One record per vehicle.

Contains:

- Vehicle ID
- Manufacturer
- Model
- Manufacture Year
- Registration Date
- Last Service Date

---

### Trips

One record per trip.

Contains:

- Trip ID
- Driver ID
- Vehicle ID
- Start Time
- End Time
- Distance
- Duration

---

### Telemetry

One record per minute.

Contains:

- GPS Latitude
- GPS Longitude
- Speed
- Accelerometer
- Gyroscope
- Timestamp

---

# 🔗 Data Relationship

```
Telemetry
     │
Trip_ID
     │
Trips
 ├────────── Driver_ID ───────── Drivers
 │
 └────────── Vehicle_ID ──────── Vehicles
```

---

# 🛠 Data Preprocessing

The following preprocessing steps were performed.

## Step 1

Loaded all datasets into Pandas.

---

## Step 2

Performed data quality checks.

- Missing values
- Duplicate rows
- Primary key validation
- Foreign key validation
- Data type conversion

---

## Step 3

Performed Exploratory Data Analysis.

- Summary statistics
- Speed distribution
- Accelerometer distribution
- Gyroscope distribution
- Trip duration analysis
- Distance analysis
- Correlation heatmap

---

## Step 4

Threshold Discovery

Thresholds were determined using percentile analysis.

Metrics analyzed:

- Speed
- Acceleration
- Gyroscope

Example thresholds:

| Metric | Threshold |
|---------|-----------|
| Speed | 95th Percentile |
| Harsh Acceleration | 95th Percentile |
| Harsh Braking | 5th Percentile |
| Sharp Turn | 95th Percentile |

---

# ⚙ Feature Engineering

Telemetry data was aggregated into trip-level features.

## Driver Behaviour Features

- Average Speed
- Maximum Speed
- Speed Variability
- Harsh Acceleration Count
- Harsh Braking Count
- Sharp Turn Count
- Overspeed Count
- Total Driving Minutes
- Night Driving Percentage
- Smooth Driving Percentage

---

## Vehicle Health Features

- Average Vibration
- Maximum Vibration
- Gyroscope Variability
- Acceleration Variability
- Vehicle Stability Index
- Sensor Noise Score
- Vehicle Age
- Days Since Last Service
- Wear Indicator

---

# 📈 Driver Risk Score

Driver risk score was calculated using weighted driving behaviour metrics.

| Feature | Weight |
|----------|---------|
| Harsh Braking | 30% |
| Harsh Acceleration | 25% |
| Sharp Turning | 20% |
| Overspeeding | 15% |
| Speed Variability | 10% |

Drivers were classified into:

- Low Risk
- Medium Risk
- High Risk

---

# 🚘 Vehicle Health Score

Vehicle health score was calculated using weighted vehicle metrics.

| Feature | Weight |
|----------|---------|
| Average Vibration | 35% |
| Gyroscope Stability | 30% |
| Vehicle Age | 20% |
| Days Since Service | 15% |

Vehicles were classified into:

- Healthy
- Moderate
- High Maintenance Risk

---

# 📦 Output Datasets

Three datasets were generated.

### master_dataset.csv

One row per trip.

Contains:

- Driver Information
- Vehicle Information
- Trip Information
- Telemetry Features
- Driver Risk Score
- Vehicle Health Score

---

### driver_features.csv

One row per driver.

Contains aggregated driver behaviour metrics and risk score.

---

### vehicle_features.csv

One row per vehicle.

Contains vehicle health metrics and maintenance indicators.

---

# 📊 Dashboard Features

## Driver Behaviour Dashboard

Includes:

- KPI Cards
- Driver Ranking
- Driver Risk Score
- Risk Category Distribution
- Average Speed Trend
- Behaviour Breakdown
- Risk Distribution
- Driver Table
- Interactive Filters

---

## Vehicle Health Dashboard

Includes:

- KPI Cards
- Vehicle Ranking
- Wear Score
- Health Category Split
- Manufacturer Analysis
- Maintenance Alerts
- Sensor Noise Analysis
- Vehicle Age Distribution
- Vehicle Table
- Interactive Filters

---

# 🧰 Technology Stack

- Python
- Pandas
- NumPy
- Matplotlib
- Seaborn
- Power BI

---

# 📈 Business Value

The dashboards help fleet managers:

- Identify risky drivers
- Improve driver safety
- Monitor vehicle health
- Detect abnormal driving behaviour
- Schedule preventive maintenance
- Reduce operational costs
- Improve fleet efficiency

---

# 🚀 Future Improvements

Future enhancements include:

- Machine Learning based Driver Risk Prediction
- Predictive Maintenance Models
- Real-time Telemetry Streaming
- Live GPS Tracking
- Route Optimization
- Fuel Consumption Analysis
- Driver Coaching Recommendations
- Accident Risk Prediction

---

# 👨‍💻 Author

**Arvind Kumar**

Email: arvindkumar005152@gmail.com

---

# 📄 License

This project was developed for the **VexarDrive x Polaris Data Scientist Internship Assessment** and is intended for educational and evaluation purposes.