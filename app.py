import plotly.express as px
import streamlit as st

from car_data import (
    CONDITION_COLORS,
    CONDITION_ORDER,
    FUEL_COLORS,
    FUEL_ORDER,
    count_missing,
    filter_ads,
    load_ads,
)

# one order and one color per category, used by every chart
CATEGORY_ORDERS = {'condition': CONDITION_ORDER, 'fuel': FUEL_ORDER}
CATEGORY_COLORS = {'condition': CONDITION_COLORS, 'fuel': FUEL_COLORS}


@st.cache_data
def get_ads():
    return load_ads()


def missing_note(ads, columns, what):
    """Says how many of the selected ads a chart can't show."""
    missing = count_missing(ads, columns)
    if missing:
        st.caption(
            f'{len(ads) - missing:,} of {len(ads):,} ads plotted. '
            f'{missing:,} have no {what} and are left out of this chart.'
        )


df = get_ads()

st.header('Used car sales ads dashboard')
st.write(
    f'Explore {len(df):,} used car ads: what the cars cost, how price relates to mileage, '
    'and how long ads stay up. Pick a vehicle type and use the checkboxes to change the charts.'
)

# filters shared by everything below
vehicle_types = ['all types'] + sorted(df['type'].unique())
selected_type = st.selectbox('Vehicle type', vehicle_types)

hide_extremes = st.checkbox('Hide extreme prices (under 100 USD or in the top 1%)', value=True)

df_view = filter_ads(
    df,
    vehicle_type=None if selected_type == 'all types' else selected_type,
    hide_extremes=hide_extremes,
)

st.write(f'Ads selected: {len(df_view):,} of {len(df):,}')

# data viewer
if st.checkbox('Show the first 100 selected ads'):
    st.dataframe(df_view.head(100))

if df_view.empty:
    st.info('No ads match these filters.')
    st.stop()

# histogram: price
st.subheader('Price distribution by condition')
fig_price = px.histogram(
    df_view,
    x='price',
    nbins=60,
    color='condition',
    category_orders=CATEGORY_ORDERS,
    color_discrete_map=CONDITION_COLORS,
)
fig_price.update_layout(xaxis_title='price (USD)', yaxis_title='number of ads')
st.plotly_chart(fig_price)

# scatter plot: price vs mileage
st.subheader('Price vs odometer reading')
color_by_fuel = st.checkbox('Color points by fuel type instead of condition')
color_column = 'fuel' if color_by_fuel else 'condition'

fig_scatter = px.scatter(
    df_view,
    x='odometer',
    y='price',
    color=color_column,
    opacity=0.4,
    category_orders=CATEGORY_ORDERS,
    color_discrete_map=CATEGORY_COLORS[color_column],
)
fig_scatter.update_layout(xaxis_title='odometer (miles)', yaxis_title='price (USD)')
st.plotly_chart(fig_scatter)
missing_note(df_view, ['odometer'], 'odometer reading')

# histogram: listing time
st.subheader('How long ads stay up')
fig_days = px.histogram(df_view, x='days_listed', nbins=50)
fig_days.update_layout(xaxis_title='days listed', yaxis_title='number of ads')
st.plotly_chart(fig_days)

st.write(f"Median days listed for these ads: {df_view['days_listed'].median():.0f}")
