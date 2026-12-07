import pandas as pd
import plotly.express as px
import streamlit as st

# load and prepare the data (same steps as in notebooks/EDA.ipynb)
df = pd.read_csv('vehicles_us.csv')
df['is_4wd'] = df['is_4wd'].fillna(0).astype(int)
df['paint_color'] = df['paint_color'].fillna('unknown')
df['date_posted'] = pd.to_datetime(df['date_posted'])
df['manufacturer'] = df['model'].str.split().str[0]
df['car_age'] = df['date_posted'].dt.year - df['model_year']

upper_price = df['price'].quantile(0.99)

st.header('Used car sales ads dashboard')
st.write(
    'Explore about 51,500 used car ads: what the cars cost, how price relates to mileage, '
    'and how long ads stay up. Pick a vehicle type and use the checkboxes to change the charts.'
)

# data viewer
if st.checkbox('Show the first 100 ads'):
    st.dataframe(df.head(100))

# filters shared by the charts below
vehicle_types = ['all types'] + sorted(df['type'].unique())
selected_type = st.selectbox('Vehicle type', vehicle_types)

hide_extremes = st.checkbox('Hide extreme prices (under 100 USD or in the top 1%)', value=True)

df_view = df.copy()
if selected_type != 'all types':
    df_view = df_view[df_view['type'] == selected_type]
if hide_extremes:
    df_view = df_view[(df_view['price'] >= 100) & (df_view['price'] <= upper_price)]

st.write(f'Ads shown: {len(df_view)}')

# histogram: price
st.subheader('Price distribution by condition')
fig_price = px.histogram(df_view, x='price', nbins=60, color='condition')
fig_price.update_layout(xaxis_title='price (USD)', yaxis_title='number of ads')
st.plotly_chart(fig_price)

# scatter plot: price vs mileage
st.subheader('Price vs odometer reading')
color_by_fuel = st.checkbox('Color points by fuel type instead of condition')
color_column = 'fuel' if color_by_fuel else 'condition'

fig_scatter = px.scatter(df_view, x='odometer', y='price', color=color_column, opacity=0.4)
fig_scatter.update_layout(xaxis_title='odometer (miles)', yaxis_title='price (USD)')
st.plotly_chart(fig_scatter)

# histogram: listing time
st.subheader('How long ads stay up')
fig_days = px.histogram(df_view, x='days_listed', nbins=50)
fig_days.update_layout(xaxis_title='days listed', yaxis_title='number of ads')
st.plotly_chart(fig_days)

st.write(f"Median days listed for these ads: {df_view['days_listed'].median():.0f}")
