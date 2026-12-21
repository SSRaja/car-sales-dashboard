# Used car sales ads dashboard

A web dashboard for exploring about 51,500 used car ads from the US (`vehicles_us.csv`). It shows what the cars cost, how price changes with condition and mileage, and how long ads stay up.

The dataset comes from the TripleTen Data Scientist course.

**Live app:** https://car-sales-dashboard-vpkd.onrender.com

The app runs on Render's free plan, which puts it to sleep when nobody uses it. If the page is slow to load, wait a minute and refresh.

## What the dashboard shows

- **Data viewer:** a checkbox shows the first 100 ads.
- **Filters:** a vehicle type selector and a checkbox that hides extreme prices (under 100 USD, mostly placeholder prices, or in the top 1%). Both apply to all charts.
- **Price distribution by condition:** a histogram of prices, colored by the car's condition.
- **Price vs odometer reading:** a scatter plot. A checkbox switches the colors from condition to fuel type.
- **How long ads stay up:** a histogram of the number of days each ad was listed, with the median.

The analysis behind the dashboard is in `notebooks/EDA.ipynb`: data quality checks, the fixes applied (missing `is_4wd` values mean "no", missing paint colors become `unknown`), and charts of price, mileage, age and listing time.

## Built with

- Python 3.14
- pandas for loading and preparing the data
- Plotly Express for the charts
- Streamlit for the web app
- Render for hosting

## Project files

```
README.md
app.py                  the Streamlit app
vehicles_us.csv         the dataset
requirements.txt        Python packages with pinned versions
.python-version         Python version used on Render
.streamlit/config.toml  Streamlit server settings for Render
notebooks/EDA.ipynb     exploratory data analysis
```

## Run it on your own computer

You need Python 3.14 (other recent versions may work) and Git.

1. Clone the repository and go into its folder:

```
git clone https://github.com/SSRaja/car-sales-dashboard.git
cd car-sales-dashboard
```

2. Create a virtual environment, activate it and install the packages:

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows, activate the environment with `.venv\Scripts\activate` instead.

3. Start the app:

```
streamlit run app.py
```

4. Open http://localhost:10000 in your browser. The port comes from `.streamlit/config.toml`.
