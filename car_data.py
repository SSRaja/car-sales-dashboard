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


# --- figures and sentences shown on the page ---

# The mileage charts stop at this odometer reading unless the full range is asked for
MILEAGE_VIEW_LIMIT = 300_000
# Width of the bands in the chart of median price by mileage
MILEAGE_BAND = 25_000
# A display rule, not a statistical one. A median can be calculated from any number of
# ads, but the page shows one only for a group of this many ads or more, so that a
# handful of ads doesn't decide a figure or a point on a chart.
MIN_GROUP_SIZE = 20
# Below this many selected ads the page warns that its figures rest on few ads
SMALL_SELECTION = 100
# The mileage comparison in the text: ads under LOW_MILEAGE against ads at HIGH_MILEAGE or more
LOW_MILEAGE = 50_000
HIGH_MILEAGE = 150_000


def posting_period(ads):
    """First and last day on which an ad in the table was posted."""
    return ads['date_posted'].min(), ads['date_posted'].max()


def _median(values):
    """Median of the values that aren't missing, or None when there are none."""
    values = values.dropna()
    return None if values.empty else float(values.median())


def summarize(ads):
    """The four numbers in the summary row. A median is None when no ad has the value."""
    return {
        'ads': len(ads),
        'median_price': _median(ads['price']),
        'median_odometer': _median(ads['odometer']),
        'with_odometer': int(ads['odometer'].notna().sum()),
        'median_days_listed': _median(ads['days_listed']),
    }


def mileage_view(ads, full_range=False):
    """Ads the mileage charts can show, and a count of the ones they leave out.

    Ads without an odometer reading are always left out. Ads above
    MILEAGE_VIEW_LIMIT are left out unless full_range is True.
    """
    with_reading = ads[ads['odometer'].notna()]
    over_limit = with_reading['odometer'] > MILEAGE_VIEW_LIMIT
    plotted = with_reading if full_range else with_reading[~over_limit]
    counts = {
        'selected': len(ads),
        'no_odometer': len(ads) - len(with_reading),
        'over_limit': int(over_limit.sum()),
        'plotted': len(plotted),
    }
    return plotted, counts


def median_price_by_mileage(ads, full_range=False):
    """Median asking price and middle half of prices per mileage band.

    Bands are MILEAGE_BAND miles wide up to MILEAGE_VIEW_LIMIT. With full_range,
    one more band holds every ad above the limit. `enough` is False for a band
    with fewer than MIN_GROUP_SIZE ads, whose median should not be shown.
    """
    plotted, _ = mileage_view(ads, full_range)
    last_band = MILEAGE_VIEW_LIMIT // MILEAGE_BAND - 1
    # an odometer reading of exactly the limit belongs to the last regular band
    band = (plotted['odometer'] // MILEAGE_BAND).clip(upper=last_band).astype(int)
    band = band.where(plotted['odometer'] <= MILEAGE_VIEW_LIMIT, last_band + 1)

    rows = []
    for number in range(last_band + 2 if full_range else last_band + 1):
        prices = plotted.loc[band == number, 'price']
        start = number * MILEAGE_BAND
        over = number > last_band
        rows.append({
            'band_start': start,
            'band_middle': start + MILEAGE_BAND / 2,
            'label': f'over {MILEAGE_VIEW_LIMIT:,} miles' if over
                     else f'{start:,} to {start + MILEAGE_BAND:,} miles',
            'ads': len(prices),
            'median_price': prices.median() if len(prices) else None,
            'q1': prices.quantile(0.25) if len(prices) else None,
            'q3': prices.quantile(0.75) if len(prices) else None,
            'enough': len(prices) >= MIN_GROUP_SIZE,
        })
    return pd.DataFrame(rows)


def mileage_band_counts(ads, full_range=False):
    """Where every selected ad ends up in the chart of medians by mileage band.

    The four groups add up to the selected ads: no odometer reading, a reading
    outside the displayed range, a band with fewer than MIN_GROUP_SIZE ads (not
    drawn), and the ads behind the medians that are drawn.
    """
    _, view = mileage_view(ads, full_range)
    bands = median_price_by_mileage(ads, full_range)
    small = (bands['ads'] > 0) & ~bands['enough']
    return {
        'selected': view['selected'],
        'no_odometer': view['no_odometer'],
        'outside_range': 0 if full_range else view['over_limit'],
        'in_small_bands': int(bands.loc[small, 'ads'].sum()),
        'small_bands': int(small.sum()),
        'represented': int(bands.loc[bands['enough'], 'ads'].sum()),
    }


def compare_low_and_high_mileage(ads):
    """Ads under LOW_MILEAGE miles against ads at HIGH_MILEAGE miles or more.

    For each group: the number of ads, the median asking price and the median
    model year. The medians are None when the group has fewer than MIN_GROUP_SIZE ads.
    """
    groups = {
        'low': ads[ads['odometer'] < LOW_MILEAGE],
        'high': ads[ads['odometer'] >= HIGH_MILEAGE],
    }
    result = {}
    for name, group in groups.items():
        enough = len(group) >= MIN_GROUP_SIZE
        result[f'{name}_ads'] = len(group)
        result[f'{name}_median_price'] = _median(group['price']) if enough else None
        result[f'{name}_median_year'] = _median(group['model_year']) if enough else None
    return result


def _usd(amount):
    return f'${amount:,.0f}'


def _ads_label(vehicle_type):
    return 'ads' if vehicle_type is None else f'{vehicle_type} ads'


def _plural(count, one, many):
    return one if count == 1 else many


def describe_prices(ads, vehicle_type=None):
    """One or two sentences on what the selected ads asked."""
    label = _ads_label(vehicle_type)
    if ads.empty:
        return f'No {label} are selected.'
    if len(ads) < MIN_GROUP_SIZE:
        return (f"Only {len(ads)} {label} {_plural(len(ads), 'is', 'are')} selected, so no median is shown. "
                f"The asking prices run from {_usd(ads['price'].min())} to {_usd(ads['price'].max())}.")
    q1, median, q3 = ads['price'].quantile([0.25, 0.5, 0.75])
    return (f'Half of the {len(ads):,} {label} asked {_usd(median)} or less. '
            f'The middle half asked between {_usd(q1)} and {_usd(q3)}.')


def _no_median(count, what):
    """Says that a group is smaller than the page asks for before showing a median."""
    if count == 0:
        return f'No ads show {what}.'
    return f"Only {count} {_plural(count, 'ad shows', 'ads show')} {what}, so no median is shown for them."


def describe_mileage(ads):
    """Sentences comparing asking prices at low and high mileage, without claiming a cause."""
    if ads['odometer'].notna().sum() == 0:
        return 'None of the selected ads has an odometer reading, so there is nothing to compare.'
    groups = compare_low_and_high_mileage(ads)
    low, high = groups['low_median_price'], groups['high_median_price']
    low_text = f'under {LOW_MILEAGE:,} miles'
    high_text = f'{HIGH_MILEAGE:,} miles or more'
    if low is None and high is None:
        return (f'Neither group has the {MIN_GROUP_SIZE} ads this page asks for before it shows a median: '
                f"{groups['low_ads']} {_plural(groups['low_ads'], 'ad shows', 'ads show')} {low_text} and "
                f"{groups['high_ads']} {_plural(groups['high_ads'], 'shows', 'show')} {high_text}.")
    if high is None:
        return f"Ads showing {low_text} asked a median of {_usd(low)}. {_no_median(groups['high_ads'], high_text)}"
    if low is None:
        return f"Ads showing {high_text} asked a median of {_usd(high)}. {_no_median(groups['low_ads'], low_text)}"
    text = (f'Ads showing {low_text} asked a median of {_usd(low)}. '
            f'Ads showing {high_text} asked a median of {_usd(high)}.')
    low_year, high_year = groups['low_median_year'], groups['high_median_year']
    if low_year is not None and high_year is not None and low_year != high_year:
        text += (f' Mileage is not the only difference between the two groups: their median '
                 f'model years are {low_year:.0f} and {high_year:.0f}.')
    return text


def describe_days_listed(ads, vehicle_type=None):
    """One or two sentences on how long the selected ads were online."""
    label = _ads_label(vehicle_type)
    if ads.empty:
        return f'No {label} are selected.'
    if len(ads) < MIN_GROUP_SIZE:
        return (f"Only {len(ads)} {label} {_plural(len(ads), 'is', 'are')} selected, so no median is shown. "
                f"They were online for {ads['days_listed'].min():.0f} to {ads['days_listed'].max():.0f} days.")
    median = ads['days_listed'].median()
    long = ads['days_listed'].quantile(0.9)
    return (f'Half of the {label} were online for {median:.0f} days or less, '
            f'and one in ten for {long:.0f} days or more.')


def _missing_and_outside(counts, outside, full_range):
    """The parts of a mileage caption about ads with no reading or outside the view."""
    parts = []
    missing = counts['no_odometer']
    if missing:
        parts.append(f"{missing:,} {_plural(missing, 'has', 'have')} no odometer reading.")
    if outside and not full_range:
        with_reading = counts['selected'] - missing
        parts.append(
            f"{outside:,} {_plural(outside, 'shows', 'show')} more than {MILEAGE_VIEW_LIMIT:,} miles "
            f"({outside / with_reading:.1%} of the ads with a reading) and "
            f"{_plural(outside, 'is', 'are')} outside this view."
        )
    return parts


def band_chart_caption(ads, full_range=False):
    """Says how many selected ads the chart of medians represents and why the others are not in it."""
    counts = mileage_band_counts(ads, full_range)
    parts = [f"{counts['represented']:,} of {counts['selected']:,} selected ads are represented in this chart."]
    parts += _missing_and_outside(counts, counts['outside_range'], full_range)
    small = counts['in_small_bands']
    if small:
        bands = counts['small_bands']
        parts.append(
            f"{small:,} {_plural(small, 'is', 'are')} in {bands} mileage {_plural(bands, 'band', 'bands')} "
            f"with fewer than {MIN_GROUP_SIZE} ads, which {_plural(bands, 'is', 'are')} not drawn."
        )
    return ' '.join(parts)


def scatter_caption(ads, full_range=False):
    """Says how many selected ads the chart of individual ads plots and why the others are not in it."""
    _, counts = mileage_view(ads, full_range)
    parts = [f"{counts['plotted']:,} of {counts['selected']:,} selected ads are plotted, one point each."]
    parts += _missing_and_outside(counts, counts['over_limit'], full_range)
    return ' '.join(parts)
