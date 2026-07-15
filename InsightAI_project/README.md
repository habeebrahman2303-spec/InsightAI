# 🛍️ InsightAI - Retail Intelligence Platform

A Streamlit-based retail analytics app for dataset upload, exploratory data analysis, and business dashboard visualization.

## Features

- CSV and Excel dataset upload
- Automatic column detection for sales, profit, product, category, region, and date fields
- Clean data preview and column summary
- Missing value analysis
- Distribution charts
- Correlation heatmap
- KPI dashboard
- Sales trend, category, product, and regional analysis
- Modern orange-white Streamlit interface

## Project Structure

```text
InsightAI/
├── app.py
├── modules/
│   ├── __init__.py
│   ├── data_loader.py
│   ├── eda.py
│   └── dashboard.py
├── utils/
│   ├── __init__.py
│   ├── helpers.py
│   └── styles.py
├── .streamlit/
│   └── config.toml
├── requirements.txt
└── README.md
```

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Tech Stack

- Python
- Streamlit
- Pandas
- NumPy
- Plotly
- OpenPyXL

## Notes

Upload a retail-style CSV or Excel dataset. The dashboard works best when the dataset contains columns similar to sales/revenue, profit, quantity, product, category, region, date, and order id.
