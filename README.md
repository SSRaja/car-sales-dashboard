# Used car sales ads dashboard

A Streamlit dashboard for exploring 51,525 used car ads from the US: what the cars cost, how price changes with condition and mileage, and how long ads stay up.

**Live app:** https://car-sales-dashboard-vpkd.onrender.com

It is the Sprint 4 project (Software Development Tools) of TripleTen's Data Scientist program. The brief and the dataset (`vehicles_us.csv`) come from the course.

The app runs on Render's free plan, which puts it to sleep when nobody uses it. The first visit after a pause can take up to a minute while it wakes up.

## What the dashboard shows

- **Filters:** a vehicle type selector and a checkbox that hides extreme prices (under 100 USD, mostly placeholder prices, or in the top 1%). Both apply to everything below them, and the page says how many ads are selected.
- **Data viewer:** a checkbox shows the first 100 of the selected ads.
- **Price distribution by condition:** a histogram of prices, colored by the car's condition.
- **Price vs odometer reading:** a scatter plot. A checkbox switches the colors from condition to fuel type. Ads without an odometer reading can't be plotted, and the caption under the chart says how many are left out (7,689 of the 50,147 ads selected by default).
- **How long ads stay up:** a histogram of the number of days each ad was listed, with the median.

Each condition and fuel type keeps the same color and the same place in the legend whatever the filters are.

The analysis behind the dashboard is in [notebooks/EDA.ipynb](notebooks/EDA.ipynb): data quality checks, the fixes applied (missing `is_4wd` values mean "no", missing paint colors become `unknown`), and charts of price, mileage, age and listing time.

## Built with

- Python 3.14
- pandas for loading and preparing the data
- Plotly Express for the charts
- Streamlit for the web app
- pytest for the tests
- Render for hosting

## Project files

```
README.md
app.py                  the Streamlit app: layout and charts
car_data.py             loading, preparing and filtering the ads
test_car_data.py        tests for car_data.py and a run of the whole app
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

## Run the tests

```
pip install pytest
pytest
```

The tests cover the data preparation, the filters and the counts of ads left out of a chart, and they run the whole app once to check that it starts without errors.
