"""Data loading, preparation and filtering for the car sales ads dashboard."""

import pandas as pd

# Ads priced under this amount are mostly placeholder prices
MIN_REAL_PRICE = 100

# Fixed order and colors, so a category keeps its color whatever the filters are.
# The colors come from the Okabe-Ito palette, which stays readable with color blindness.
CONDITION_ORDER = ['new', 'like new', 'excellent', 'good', 'fair', 'salvage']
CONDITION_COLORS = {
    'new': '#009E73',
    'like new': '#56B4E9',
    'excellent': '#0072B2',
    'good': '#E69F00',
    'fair': '#D55E00',
    'salvage': '#CC79A7',
}
FUEL_ORDER = ['gas', 'diesel', 'hybrid', 'electric', 'other']
FUEL_COLORS = {
    'gas': '#0072B2',
    'diesel': '#E69F00',
    'hybrid': '#009E73',
    'electric': '#56B4E9',
    'other': '#999999',
}


def prepare(ads):
    """Returns a cleaned copy of the raw ads (same steps as in notebooks/EDA.ipynb)."""
    ads = ads.copy()
    # a missing is_4wd means the car is not four-wheel drive
    ads['is_4wd'] = ads['is_4wd'].fillna(0).astype(int)
    ads['paint_color'] = ads['paint_color'].fillna('unknown')
    ads['date_posted'] = pd.to_datetime(ads['date_posted'])
    ads['manufacturer'] = ads['model'].str.split().str[0]
    ads['car_age'] = ads['date_posted'].dt.year - ads['model_year']
    return ads


def load_ads(path='vehicles_us.csv'):
    """Reads the ads file and prepares it."""
    return prepare(pd.read_csv(path))


def top_price_limit(ads):
    """Price at the 99th percentile: ads above it count as extreme."""
    return ads['price'].quantile(0.99)


def filter_ads(ads, vehicle_type=None, hide_extremes=True):
    """Keeps one vehicle type (None keeps all) and, if asked, drops extreme prices.

    Extreme prices are those under MIN_REAL_PRICE or above the 99th percentile
    of all ads, so the limit does not move when the vehicle type changes.
    """
    selected = ads
    if vehicle_type is not None:
        selected = selected[selected['type'] == vehicle_type]
    if hide_extremes:
        selected = selected[
            (selected['price'] >= MIN_REAL_PRICE) & (selected['price'] <= top_price_limit(ads))
        ]
    return selected


def count_missing(ads, columns):
    """Number of ads a chart leaves out because any of its columns is missing."""
    return int(ads[columns].isna().any(axis=1).sum())
