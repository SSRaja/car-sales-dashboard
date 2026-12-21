from html import escape

import streamlit as st

import charts
from car_data import (
    CONDITION_COLORS,
    CONDITION_ORDER,
    FUEL_COLORS,
    FUEL_ORDER,
    MILEAGE_VIEW_LIMIT,
    MIN_GROUP_SIZE,
    SMALL_SELECTION,
    describe_days_listed,
    describe_mileage,
    describe_prices,
    filter_ads,
    load_ads,
    median_price_by_mileage,
    mileage_view,
    posting_period,
    summarize,
)

# one order and one color per category, used by every chart
CATEGORY_ORDERS = {'condition': CONDITION_ORDER, 'fuel': FUEL_ORDER}
CATEGORY_COLORS = {'condition': CONDITION_COLORS, 'fuel': FUEL_COLORS}

# the charts need no toolbar; they don't zoom, so the page scrolls normally on a phone
CHART_CONFIG = {'displayModeBar': False}

STYLE = """
<style>
.kicker {
    font-size: 0.8rem; font-weight: 600; letter-spacing: 0.09em; text-transform: uppercase;
    color: #B14E00; margin: 0;
}
.summary {
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 0 1.5rem;
    border-top: 2px solid #2F2D2B; border-bottom: 1px solid #D9D3C7; padding: 0.9rem 0 1rem;
}
.summary .label {
    display: block; font-size: 0.72rem; font-weight: 600; letter-spacing: 0.07em;
    text-transform: uppercase; color: #6F6A63;
}
.summary .value {
    display: block; font-family: "Source Serif 4", "Source Serif Pro", "Source Serif", Georgia, serif;
    font-size: 1.9rem; line-height: 1.25; color: #2F2D2B;
}
.summary .note { display: block; font-size: 0.8rem; color: #6F6A63; }
.answer { font-size: 1.12rem; line-height: 1.55; margin: 0; }
.key { display: flex; flex-wrap: wrap; gap: 0.25rem 1rem; font-size: 0.85rem; color: #6F6A63; margin: 0; }
.key span { white-space: nowrap; }
.key i { display: inline-block; width: 0.7rem; height: 0.7rem; border-radius: 2px; margin-right: 0.35rem; }
@media (max-width: 640px) {
    .summary { grid-template-columns: repeat(2, 1fr); row-gap: 0.9rem; }
    .summary .value { font-size: 1.6rem; }
}
</style>
"""


@st.cache_data
def get_ads():
    return load_ads()


def answer(text):
    """The sentence under a question."""
    st.html(f'<p class="answer">{escape(text)}</p>')


def color_key(items):
    """A row of color swatches with labels, in place of a chart legend."""
    swatches = ''.join(
        f'<span><i style="background:{color}"></i>{escape(label)}</span>' for label, color in items
    )
    st.html(f'<p class="key">{swatches}</p>')


def summary_row(numbers, total):
    """Four numbers about the selected ads."""
    def number(value, pattern):
        return 'no data' if value is None else pattern.format(value)

    cells = [
        ('Ads selected', f"{numbers['ads']:,}", f'of {total:,}'),
        ('Median asking price', number(numbers['median_price'], '${:,.0f}'), 'not a sale price'),
        ('Median odometer', number(numbers['median_odometer'], '{:,.0f} mi'),
         f"from {numbers['with_odometer']:,} ads with a reading"),
        ('Median days listed', number(numbers['median_days_listed'], '{:.0f}'), 'days online'),
    ]
    html = ''.join(
        f'<div><span class="label">{label}</span><span class="value">{value}</span>'
        f'<span class="note">{note}</span></div>'
        for label, value, note in cells
    )
    st.html(f'<div class="summary">{html}</div>')


st.set_page_config(page_title='What were used cars listed for?', layout='centered')
st.html(STYLE)

df = get_ads()
first_day, last_day = posting_period(df)

st.html(f'<p class="kicker">US used car ads &middot; {first_day:%B %Y} through {last_day:%B %Y}</p>')
st.title('What were used cars listed for?')
st.markdown(
    f'{len(df):,} ads for used cars in the US, posted from '
    f'**{first_day:%B} {first_day.day}, {first_day.year} to {last_day:%B} {last_day.day}, {last_day.year}**. '
    'Every figure here is an asking price from an ad in that period. '
    "It isn't what a car sold for, and it isn't today's market."
)

# filters shared by everything below
vehicle_types = ['all types'] + sorted(df['type'].unique())
selected_type = st.pills('Vehicle type', vehicle_types, default='all types', required=True)
hide_extremes = st.toggle('Hide extreme prices (under 100 USD or in the top 1%)', value=True)

vehicle_type = None if selected_type == 'all types' else selected_type
df_view = filter_ads(df, vehicle_type=vehicle_type, hide_extremes=hide_extremes)

if df_view.empty:
    st.info('No ads match these filters.')
    st.stop()

summary_row(summarize(df_view), len(df))
if len(df_view) < SMALL_SELECTION:
    st.caption(
        f'Only {len(df_view)} ads are selected. With so few, a handful of ads can move every figure on this page.'
    )

# 1. asking prices
st.header('1. What were sellers asking?')
answer(describe_prices(df_view, vehicle_type))
color_key([(condition, CONDITION_COLORS[condition]) for condition in CONDITION_ORDER
           if (df_view['condition'] == condition).any()])
st.plotly_chart(
    charts.price_histogram(df_view, CONDITION_ORDER, CONDITION_COLORS), theme=None, config=CHART_CONFIG,
    alt='Histogram of asking prices, stacked by the condition stated in the ad, with the median marked.',
)
st.caption('Each bar is stacked by the condition stated in the ad.')

# 2. asking price and mileage
st.header('2. How do asking prices vary by mileage?')
answer(describe_mileage(df_view))

left, right = st.columns([3, 2], vertical_alignment='bottom')
mileage_chart = left.segmented_control(
    'Chart', ['Median by mileage band', 'Individual ads'], default='Median by mileage band', required=True,
)
full_range = right.toggle(f'Show ads over {MILEAGE_VIEW_LIMIT:,} miles')
plotted, counts = mileage_view(df_view, full_range)

fig_bands = charts.mileage_bands(df_view, full_range) if mileage_chart == 'Median by mileage band' else None
if mileage_chart == 'Median by mileage band' and fig_bands is None:
    st.info(f'No mileage band has {MIN_GROUP_SIZE} ads or more, so there are no medians to show. '
            'The individual ads are shown instead.')

if plotted.empty:
    st.info('None of the selected ads can be plotted by mileage.')
elif fig_bands is not None:
    color_key([('median asking price', charts.ACCENT), ('middle half of asking prices', charts.ACCENT_SOFT)])
    st.plotly_chart(
        fig_bands, theme=None, config=CHART_CONFIG,
        alt='Median asking price for each 25,000-mile band of odometer reading, with the middle half of prices.',
    )
else:
    color_by_fuel = st.checkbox('Color points by fuel type instead of condition')
    color_column = 'fuel' if color_by_fuel else 'condition'
    color_key([(category, CATEGORY_COLORS[color_column][category]) for category in CATEGORY_ORDERS[color_column]
               if (plotted[color_column] == category).any()])
    st.plotly_chart(
        charts.mileage_scatter(plotted, color_column, CATEGORY_ORDERS[color_column],
                               CATEGORY_COLORS[color_column], full_range),
        theme=None, config=CHART_CONFIG,
        alt=f'Scatter plot of asking price against odometer reading, one point per ad, colored by {color_column}.',
    )

# what the mileage chart leaves out
note = f"{counts['plotted']:,} of {counts['selected']:,} selected ads plotted."
if counts['no_odometer'] == 1:
    note += ' 1 has no odometer reading and is left out.'
elif counts['no_odometer']:
    note += f" {counts['no_odometer']:,} have no odometer reading and are left out."
if counts['over_limit'] and not full_range:
    with_reading = counts['selected'] - counts['no_odometer']
    shows, are = ('shows', 'is') if counts['over_limit'] == 1 else ('show', 'are')
    note += (f" {counts['over_limit']:,} {shows} more than {MILEAGE_VIEW_LIMIT:,} miles "
             f"({counts['over_limit'] / with_reading:.1%} of the ads with a reading) and {are} outside this view.")
if fig_bands is not None:
    bands = median_price_by_mileage(df_view, full_range)
    thin = int(((bands['ads'] > 0) & ~bands['enough']).sum())
    if thin:
        note += (f' {thin} mileage band{"s have" if thin > 1 else " has"} fewer than {MIN_GROUP_SIZE} ads '
                 f'and show{"" if thin > 1 else "s"} no median.')
st.caption(note)

# 3. listing time
st.header('3. How long did listings stay online?')
answer(describe_days_listed(df_view, vehicle_type))
st.plotly_chart(
    charts.days_listed_histogram(df_view), theme=None, config=CHART_CONFIG,
    alt='Histogram of the number of days each ad was listed, with the median marked.',
)
st.caption("The data doesn't say why an ad came down, so this is time online, not time to sale.")

# the ads themselves
st.header('The ads behind these figures')
st.write(f'Ads selected: {len(df_view):,} of {len(df):,}')
if st.checkbox('Show the first 100 selected ads'):
    st.dataframe(df_view.head(100))

st.caption(
    'Data: a set of US used car ads from the TripleTen Data Scientist course. '
    'Prices under 100 USD are mostly placeholders, which is why they are hidden by default together with the top 1%. '
    'Code and analysis: [github.com/SSRaja/car-sales-dashboard](https://github.com/SSRaja/car-sales-dashboard).'
)
