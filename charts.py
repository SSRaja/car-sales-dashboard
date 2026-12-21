"""Plotly figures for the dashboard. Each function takes prepared ads and returns a figure."""

import plotly.graph_objects as go

from car_data import MILEAGE_BAND, MILEAGE_VIEW_LIMIT, median_price_by_mileage

# one look for every chart on the page
PAPER = '#FBFAF7'
INK = '#2F2D2B'
MUTED = '#6F6A63'
GRID = '#E7E2D9'
AXIS = '#BDB6AA'
ACCENT = '#D55E00'
ACCENT_SOFT = 'rgba(213, 94, 0, 0.18)'
FONT = '"Source Sans 3", "Source Sans Pro", "Source Sans", sans-serif'


def _style(fig, x_title, y_title, height=380):
    """Shared layout: warm background, quiet grid, axis titles in plain words."""
    fig.update_layout(
        height=height,
        paper_bgcolor=PAPER,
        plot_bgcolor=PAPER,
        font=dict(family=FONT, size=14, color=INK),
        margin=dict(l=4, r=16, t=40, b=4),
        showlegend=False,
        # no drag zoom, so the page scrolls normally on a phone
        dragmode=False,
        barmode='stack',
        bargap=0.06,
        hoverlabel=dict(bgcolor='white', bordercolor=AXIS, font=dict(family=FONT, size=13, color=INK)),
    )
    fig.update_xaxes(
        title=dict(text=x_title, font=dict(size=13, color=MUTED)),
        showgrid=False, zeroline=False, linecolor=AXIS, ticks='outside', tickcolor=AXIS,
        tickfont=dict(size=13, color=MUTED), fixedrange=True, automargin=True,
    )
    fig.update_yaxes(
        gridcolor=GRID, zeroline=False, rangemode='tozero',
        tickfont=dict(size=13, color=MUTED), fixedrange=True, automargin=True,
    )
    # the y axis title sits above the axis, read left to right
    fig.add_annotation(
        text=y_title, xref='paper', yref='paper', x=0, y=1, xanchor='left', yanchor='bottom',
        yshift=12, showarrow=False, font=dict(size=13, color=MUTED),
    )
    return fig


def _mark_median(fig, value, text):
    """Vertical line at the median with its value written next to it."""
    fig.add_vline(x=value, line_width=1.5, line_dash='dot', line_color=INK)
    fig.add_annotation(
        text=text, x=value, yref='paper', y=1, xanchor='left', yanchor='top', xshift=6,
        showarrow=False, font=dict(size=13, color=INK), bgcolor=PAPER,
    )


def price_histogram(ads, order, colors):
    """Asking prices in equal steps, stacked by condition."""
    step = 1_000 if ads['price'].max() <= 50_000 else 5_000
    fig = go.Figure()
    for condition in order:
        prices = ads.loc[ads['condition'] == condition, 'price']
        if prices.empty:
            continue
        fig.add_trace(go.Histogram(
            x=prices, name=condition, marker_color=colors[condition],
            xbins=dict(start=0, size=step),
            hovertemplate='%{y:,} ads asking $%{x}<extra>' + condition + '</extra>',
        ))
    _style(fig, 'asking price', 'number of ads')
    fig.update_xaxes(tickprefix='$', tickformat=',')
    fig.update_yaxes(tickformat=',')
    median = ads['price'].median()
    _mark_median(fig, median, f'median ${median:,.0f}')
    return fig


def mileage_bands(ads, full_range=False):
    """Median asking price per mileage band, with the middle half of prices as a bar.

    Returns None when no band has enough ads for a median.
    """
    bands = median_price_by_mileage(ads, full_range)
    bands = bands[bands['enough']].copy()
    if bands.empty:
        return None
    # the band above the view limit is drawn one step to the right of the others
    over = bands['band_start'] >= MILEAGE_VIEW_LIMIT
    bands['x'] = bands['band_middle'].where(~over, MILEAGE_VIEW_LIMIT + 1.5 * MILEAGE_BAND)
    details = bands[['label', 'ads', 'q1', 'q3']].to_numpy()

    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=bands['x'], y=bands['q3'] - bands['q1'], base=bands['q1'], width=MILEAGE_BAND * 0.82,
        marker_color=ACCENT_SOFT, hoverinfo='skip',
    ))
    fig.add_trace(go.Scatter(
        x=bands['x'], y=bands['median_price'], mode='lines+markers',
        line=dict(color=ACCENT, width=2), marker=dict(color=ACCENT, size=9),
        customdata=details,
        hovertemplate=('%{customdata[0]}<br>median asking price $%{y:,.0f}<br>'
                       'middle half $%{customdata[2]:,.0f} to $%{customdata[3]:,.0f}<br>'
                       '%{customdata[1]:,} ads<extra></extra>'),
    ))
    # the first and last medians are written on the chart
    for row, anchor in ((bands.iloc[0], 'left'), (bands.iloc[-1], 'right')):
        fig.add_annotation(
            text=f"${row['median_price']:,.0f}", x=row['x'], y=row['median_price'],
            xanchor=anchor, yanchor='bottom', yshift=10, showarrow=False,
            font=dict(size=13, color=INK),
        )
        if len(bands) == 1:
            break

    _style(fig, 'odometer reading (miles)', 'asking price')
    ticks = list(range(0, MILEAGE_VIEW_LIMIT + 1, 50_000))
    labels = ['0'] + [f'{tick // 1000}k' for tick in ticks[1:]]
    right_edge = MILEAGE_VIEW_LIMIT
    if full_range:
        ticks.append(MILEAGE_VIEW_LIMIT + 1.5 * MILEAGE_BAND)
        labels.append(f'over {MILEAGE_VIEW_LIMIT // 1000}k')
        right_edge = MILEAGE_VIEW_LIMIT + 2 * MILEAGE_BAND
    fig.update_xaxes(tickvals=ticks, ticktext=labels, range=[-MILEAGE_BAND * 0.2, right_edge + MILEAGE_BAND * 0.2])
    fig.update_yaxes(tickprefix='$', tickformat=',')
    return fig


def mileage_scatter(plotted, color_column, order, colors, full_range=False):
    """One point per ad with an odometer reading."""
    # many points are drawn faint so dense areas show; a few points are drawn solid
    many = len(plotted) > 2_000
    fig = go.Figure()
    for category in order:
        group = plotted[plotted[color_column] == category]
        if group.empty:
            continue
        fig.add_trace(go.Scattergl(
            x=group['odometer'], y=group['price'], mode='markers', name=category,
            marker=dict(color=colors[category], size=5 if many else 8, opacity=0.3 if many else 0.85),
            hovertemplate='asking $%{y:,.0f}<br>%{x:,.0f} miles<extra>' + category + '</extra>',
        ))
    _style(fig, 'odometer reading (miles)', 'asking price')
    right_edge = plotted['odometer'].max() if full_range else MILEAGE_VIEW_LIMIT
    fig.update_xaxes(range=[-right_edge * 0.02, right_edge * 1.02], tickformat='~s')
    fig.update_yaxes(tickprefix='$', tickformat=',')
    return fig


def days_listed_histogram(ads):
    """Days each ad was listed, in five-day steps."""
    fig = go.Figure(go.Histogram(
        x=ads['days_listed'], marker_color=ACCENT, xbins=dict(start=0, size=5),
        hovertemplate='%{y:,} ads listed %{x} days<extra></extra>',
    ))
    _style(fig, 'days listed', 'number of ads', height=320)
    fig.update_yaxes(tickformat=',')
    median = ads['days_listed'].median()
    _mark_median(fig, median, f'median {median:.0f} days')
    return fig
