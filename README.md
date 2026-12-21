# What were used cars listed for?

A Streamlit dashboard over 51,525 US used car ads posted from May 2018 through April 2019. It answers three questions about the ads you select: what sellers were asking, how asking prices vary with mileage, and how long listings stayed online.

**Live app:** https://car-sales-dashboard-vpkd.onrender.com

![The dashboard with all vehicle types selected: the summary row, the histogram of asking prices and the median asking price by mileage band](screenshots/dashboard.png)

It is the Sprint 4 project (Software Development Tools) of TripleTen's Data Scientist program. The brief and the dataset (`vehicles_us.csv`) come from the course. The page was redesigned after the course project; the data preparation is the same.

The app runs on Render's free plan, which puts it to sleep when nobody uses it. The first visit after a pause can take up to a minute while it wakes up.

## What the figures are

- **Asking prices, not sale prices.** The data is ads. It doesn't say what a car sold for, or whether it sold.
- **One period.** The ads were posted between May 1, 2018 and April 19, 2019. Nothing here describes today's market.
- **Comparisons, not causes.** Cars with more miles are also older, so the mileage section compares groups of ads and says so.

## What the dashboard shows

- **Filters:** vehicle type chips and a switch that hides extreme prices (under 100 USD, mostly placeholder prices, or in the top 1%). Both apply to everything below them.
- **Summary row:** ads selected, median asking price, median mileage and median days listed.
- **What were sellers asking?** A sentence with the median and the middle half of asking prices, then a histogram stacked by the condition stated in the ad.
- **How do asking prices vary by mileage?** The median asking price of ads under 50,000 miles and of ads at 150,000 miles or more, with the median model year of each group. The chart shows the median and the middle half of asking prices for each 25,000-mile band. A second view plots the individual ads, colored by condition or fuel type.
- **How long did listings stay online?** The median and the 90th percentile of days listed, and a histogram.
- **The ads themselves:** a checkbox shows the first 100 of the selected ads.

The mileage charts stop at 300,000 miles by default. That view holds 99.3% of the ads that have an odometer reading (42,172 of 42,458 with the default filters), and a switch brings in the rest.

Each mileage chart says what it shows and what it leaves out. Under the chart of medians, the caption gives the number of selected ads behind the medians that are drawn, and counts the rest by reason: no odometer reading, a reading outside the view, or a band that is not drawn. Under the individual ads it gives the number of points plotted. For offroad vehicles, for example, 182 of the 208 selected ads are plotted as points, and 101 are represented in the chart of medians.

**The 20-ad rule.** A median is shown only for a group of 20 ads or more, and a mileage band is drawn only when it has that many. A median can be calculated from fewer; this is a choice about what to show, so that a handful of ads doesn't decide a figure. The line of medians breaks where a band is not drawn. When no band has 20 ads (buses, with 24 ads in all), the page shows the individual ads, locks the chart control there and says why; the chart you had picked comes back when a selection supports it. Below 100 selected ads the page also notes that every figure rests on few ads.

Each condition and fuel type keeps the same color and the same order whatever the filters are. The charts don't zoom, so the page scrolls normally on a phone.

The analysis behind the dashboard is in [notebooks/EDA.ipynb](notebooks/EDA.ipynb): data quality checks, the fixes applied (missing `is_4wd` values mean "no", missing paint colors become `unknown`), and charts of price, mileage, age and listing time.

## Built with

- Python 3.14
- pandas for loading and preparing the data
- Plotly for the charts
- Streamlit for the web app
- pytest for the tests
- Render for hosting

## Project files

```
README.md
app.py                  the Streamlit page: layout, filters and text
car_data.py             loading, preparing and filtering the ads, and the figures and sentences on the page
charts.py               the Plotly charts
test_car_data.py        tests for the calculations, the sentences, the charts and runs of the whole app
vehicles_us.csv         the dataset
requirements.txt        Python packages with pinned versions
.python-version         Python version used on Render
.streamlit/config.toml  Streamlit server settings for Render and the page theme
screenshots/            the picture at the top of this file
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

The tests cover the data preparation, the filters, the figures and sentences on the page (including selections with few ads, no odometer readings or an empty comparison group), the counts in each mileage caption, the break in the line of medians, and the charts. Four tests run the whole app and work its controls, including the switch to the individual ads when no band can be drawn. A GitHub Actions workflow runs them on every pull request.
