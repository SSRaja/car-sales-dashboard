import pandas as pd
import pytest

import charts
from car_data import (
    CONDITION_COLORS,
    CONDITION_ORDER,
    FUEL_COLORS,
    FUEL_ORDER,
    MIN_GROUP_SIZE,
    band_chart_caption,
    compare_low_and_high_mileage,
    count_missing,
    describe_days_listed,
    describe_mileage,
    describe_prices,
    filter_ads,
    load_ads,
    median_price_by_mileage,
    mileage_band_counts,
    mileage_view,
    posting_period,
    prepare,
    scatter_caption,
    summarize,
    top_price_limit,
)


@pytest.fixture(scope='module')
def ads():
    return load_ads('vehicles_us.csv')


def small_ads():
    return pd.DataFrame({
        'price': [50, 5000, 9000, 400000],
        'model_year': [2010.0, None, 2015.0, 2018.0],
        'model': ['ford f-150', 'honda civic', 'toyota camry', 'bmw x5'],
        'condition': ['good', 'fair', 'excellent', 'new'],
        'fuel': ['gas', 'gas', 'hybrid', 'diesel'],
        'odometer': [120000.0, None, 60000.0, 10.0],
        'type': ['truck', 'sedan', 'sedan', 'SUV'],
        'paint_color': ['red', None, 'blue', None],
        'is_4wd': [1.0, None, None, 1.0],
        'date_posted': ['2018-06-23', '2019-01-05', '2018-11-30', '2019-03-01'],
        'days_listed': [19, 50, 7, 33],
    })


def test_prepare_fills_and_derives_columns():
    raw = small_ads()
    ads = prepare(raw)
    assert ads['is_4wd'].tolist() == [1, 0, 0, 1]
    assert ads['paint_color'].tolist() == ['red', 'unknown', 'blue', 'unknown']
    assert ads['manufacturer'].tolist() == ['ford', 'honda', 'toyota', 'bmw']
    assert ads['car_age'].iloc[0] == 8
    assert pd.isna(ads['car_age'].iloc[1])
    # the raw table is left as it was
    assert raw['paint_color'].isna().sum() == 2


def test_filter_by_type_keeps_only_that_type():
    ads = prepare(small_ads())
    sedans = filter_ads(ads, vehicle_type='sedan', hide_extremes=False)
    assert sedans['type'].unique().tolist() == ['sedan']
    assert len(sedans) == 2


def test_no_filters_keeps_every_ad():
    ads = prepare(small_ads())
    assert len(filter_ads(ads, vehicle_type=None, hide_extremes=False)) == len(ads)


def test_hide_extremes_drops_placeholder_and_top_prices():
    ads = prepare(small_ads())
    kept = filter_ads(ads, hide_extremes=True)
    assert kept['price'].min() >= 100
    assert kept['price'].max() <= top_price_limit(ads)
    assert 50 not in kept['price'].tolist()
    assert 400000 not in kept['price'].tolist()


def test_price_limit_does_not_depend_on_the_selected_type():
    ads = prepare(small_ads())
    sedans = filter_ads(ads, vehicle_type='sedan', hide_extremes=True)
    assert sedans['price'].max() <= top_price_limit(ads)


def test_unknown_type_gives_an_empty_table():
    ads = prepare(small_ads())
    assert filter_ads(ads, vehicle_type='bus').empty


def test_count_missing():
    ads = prepare(small_ads())
    assert count_missing(ads, ['odometer']) == 1
    assert count_missing(ads, ['price']) == 0
    assert count_missing(ads, ['odometer', 'model_year']) == 1


def test_every_category_in_the_data_has_an_order_and_a_color(ads):
    assert set(ads['condition'].unique()) == set(CONDITION_ORDER) == set(CONDITION_COLORS)
    assert set(ads['fuel'].unique()) == set(FUEL_ORDER) == set(FUEL_COLORS)


def test_counts_in_the_real_data(ads):
    assert len(ads) == 51525
    selected = filter_ads(ads, hide_extremes=True)
    assert len(selected) == 50147
    assert count_missing(selected, ['odometer']) == 7689


def made_up_ads(odometers, prices=None, years=None):
    """Prepared ads with the given odometer readings; everything else is filler."""
    count = len(odometers)
    return prepare(pd.DataFrame({
        'price': prices if prices is not None else [10000] * count,
        'model_year': years if years is not None else [2012.0] * count,
        'model': ['ford focus'] * count,
        'condition': ['good'] * count,
        'fuel': ['gas'] * count,
        'odometer': odometers,
        'type': ['sedan'] * count,
        'paint_color': ['red'] * count,
        'is_4wd': [0.0] * count,
        'date_posted': ['2018-07-01'] * count,
        'days_listed': list(range(count)),
    }))


def test_posting_period_of_the_real_data(ads):
    first, last = posting_period(ads)
    assert (first.year, first.month, first.day) == (2018, 5, 1)
    assert (last.year, last.month, last.day) == (2019, 4, 19)


def test_summary_ignores_missing_odometer_readings():
    numbers = summarize(prepare(small_ads()))
    assert numbers['ads'] == 4
    assert numbers['with_odometer'] == 3
    assert numbers['median_odometer'] == 60000
    assert numbers['median_days_listed'] == 26


def test_summary_without_any_odometer_reading():
    numbers = summarize(made_up_ads([None, None, None]))
    assert numbers['median_odometer'] is None
    assert numbers['with_odometer'] == 0
    assert numbers['median_price'] == 10000


def test_mileage_view_counts_what_it_leaves_out():
    ads = made_up_ads([10.0, 300000.0, 300001.0, 990000.0, None])
    plotted, counts = mileage_view(ads)
    assert counts == {'selected': 5, 'no_odometer': 1, 'over_limit': 2, 'plotted': 2}
    assert plotted['odometer'].max() == 300000
    plotted, counts = mileage_view(ads, full_range=True)
    assert counts['plotted'] == 4
    assert counts['over_limit'] == 2


def test_mileage_view_in_the_real_data(ads):
    selected = filter_ads(ads, hide_extremes=True)
    _, counts = mileage_view(selected)
    assert counts == {'selected': 50147, 'no_odometer': 7689, 'over_limit': 286, 'plotted': 42172}
    # 99.3% of the ads with a reading are inside the default view
    assert round(counts['plotted'] / (counts['selected'] - counts['no_odometer']), 3) == 0.993


def test_mileage_bands_cover_the_default_view():
    ads = made_up_ads([0.0, 24999.0, 25000.0, 299999.0, 300000.0, 300001.0])
    bands = median_price_by_mileage(ads)
    assert len(bands) == 12
    assert bands['ads'].tolist() == [2, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 2]
    assert bands['ads'].sum() == 5
    assert pd.isna(bands['median_price'].iloc[2])
    assert not bands['enough'].any()


def test_full_range_adds_one_band_for_everything_above_the_limit():
    ads = made_up_ads([300000.0, 300001.0, 990000.0])
    bands = median_price_by_mileage(ads, full_range=True)
    assert len(bands) == 13
    assert bands['ads'].iloc[-2] == 1
    assert bands['ads'].iloc[-1] == 2
    assert bands['label'].iloc[-1] == 'over 300,000 miles'


def test_a_band_needs_enough_ads_for_a_median():
    readings = [10000.0] * MIN_GROUP_SIZE + [60000.0] * (MIN_GROUP_SIZE - 1)
    prices = [20000] * MIN_GROUP_SIZE + [9000] * (MIN_GROUP_SIZE - 1)
    bands = median_price_by_mileage(made_up_ads(readings, prices))
    assert bands['enough'].tolist()[:3] == [True, False, False]
    assert bands['median_price'].iloc[0] == 20000


def test_mileage_comparison_uses_its_limits_and_group_size():
    readings = [49999.0] * MIN_GROUP_SIZE + [50000.0, 149999.0] + [150000.0] * MIN_GROUP_SIZE
    prices = [18000] * MIN_GROUP_SIZE + [1, 1] + [5000] * MIN_GROUP_SIZE
    years = [2016.0] * MIN_GROUP_SIZE + [2010.0, 2010.0] + [2005.0] * MIN_GROUP_SIZE
    groups = compare_low_and_high_mileage(made_up_ads(readings, prices, years))
    assert groups['low_ads'] == groups['high_ads'] == MIN_GROUP_SIZE
    assert groups['low_median_price'] == 18000
    assert groups['high_median_price'] == 5000
    assert (groups['low_median_year'], groups['high_median_year']) == (2016, 2005)

    too_few = compare_low_and_high_mileage(made_up_ads(readings[1:], prices[1:], years[1:]))
    assert too_few['low_ads'] == MIN_GROUP_SIZE - 1
    assert too_few['low_median_price'] is None
    assert too_few['high_median_price'] == 5000


def test_sentences_for_the_real_data(ads):
    selected = filter_ads(ads, hide_extremes=True)
    assert describe_prices(selected) == (
        'Half of the 50,147 ads asked $9,200 or less. The middle half asked between $5,250 and $16,500.'
    )
    mileage = describe_mileage(selected)
    assert 'under 50,000 miles asked a median of $19,700' in mileage
    assert '150,000 miles or more asked a median of $5,490' in mileage
    assert 'median model years are 2016 and 2006' in mileage
    assert describe_days_listed(selected) == (
        'Half of the ads were online for 33 days or less, and one in ten for 77 days or more.'
    )
    assert describe_prices(filter_ads(ads, 'SUV'), 'SUV').startswith('Half of the 12,036 SUV ads asked')


def test_sentences_with_too_few_ads():
    few = prepare(small_ads())
    assert describe_prices(few, 'sedan') == (
        'Only 4 sedan ads are selected, so no median is shown. The asking prices run from $50 to $400,000.'
    )
    assert describe_days_listed(few).startswith('Only 4 ads are selected, so no median is shown.')
    assert describe_mileage(few) == (
        'Neither group has the 20 ads this page asks for before it shows a median: '
        '1 ad shows under 50,000 miles and 0 show 150,000 miles or more.'
    )
    empty = few[few['price'] < 0]
    assert describe_prices(empty) == 'No ads are selected.'
    assert describe_days_listed(empty, 'bus') == 'No bus ads are selected.'


def test_mileage_sentence_when_readings_are_missing_or_one_sided():
    assert 'None of the selected ads has an odometer reading' in describe_mileage(made_up_ads([None, None]))

    only_low = made_up_ads([20000.0] * MIN_GROUP_SIZE + [200000.0])
    text = describe_mileage(only_low)
    assert 'under 50,000 miles asked a median of $10,000' in text
    assert text.endswith('Only 1 ad shows 150,000 miles or more, so no median is shown for them.')

    no_high = made_up_ads([20000.0] * MIN_GROUP_SIZE)
    assert describe_mileage(no_high).endswith('No ads show 150,000 miles or more.')


def test_bus_ads_in_the_real_data_are_too_few_to_compare(ads):
    buses = filter_ads(ads, 'bus')
    assert len(buses) == 24
    assert describe_mileage(buses).startswith('Neither group has the 20 ads')
    assert not median_price_by_mileage(buses)['enough'].any()
    assert charts.mileage_bands(buses) is None


def test_band_chart_counts_only_the_ads_behind_a_drawn_median(ads):
    # ads in the displayed range, and the ads in bands that are drawn
    expected = {'offroad': (182, 101), 'other': (220, 155), 'convertible': (353, 316), 'coupe': (1860, 1831)}
    for vehicle_type, (in_range, represented) in expected.items():
        selected = filter_ads(ads, vehicle_type)
        _, view = mileage_view(selected)
        counts = mileage_band_counts(selected)
        assert view['plotted'] == in_range
        assert counts['represented'] == represented
        assert counts['in_small_bands'] == in_range - represented


def test_band_chart_groups_add_up_to_the_selected_ads(ads):
    for vehicle_type in [None] + sorted(ads['type'].unique()):
        selected = filter_ads(ads, vehicle_type)
        for full_range in (False, True):
            counts = mileage_band_counts(selected, full_range)
            parts = (counts['no_odometer'] + counts['outside_range']
                     + counts['in_small_bands'] + counts['represented'])
            assert parts == counts['selected'] == len(selected)
            if full_range:
                assert counts['outside_range'] == 0


def test_captions_tell_the_two_mileage_charts_apart(ads):
    offroad = filter_ads(ads, 'offroad')
    assert band_chart_caption(offroad) == (
        '101 of 208 selected ads are represented in this chart. 25 have no odometer reading. '
        '1 shows more than 300,000 miles (0.5% of the ads with a reading) and is outside this view. '
        '81 are in 9 mileage bands with fewer than 20 ads, which are not drawn.'
    )
    assert scatter_caption(offroad) == (
        '182 of 208 selected ads are plotted, one point each. 25 have no odometer reading. '
        '1 shows more than 300,000 miles (0.5% of the ads with a reading) and is outside this view.'
    )
    # with the full range the ad over 300,000 miles joins a band that is too small to draw
    assert band_chart_caption(offroad, full_range=True) == (
        '101 of 208 selected ads are represented in this chart. 25 have no odometer reading. '
        '82 are in 10 mileage bands with fewer than 20 ads, which are not drawn.'
    )
    everything = filter_ads(ads)
    assert band_chart_caption(everything) == scatter_caption(everything).replace(
        'are plotted, one point each.', 'are represented in this chart.'
    )


def test_captions_with_made_up_ads():
    readings = [10000.0] * MIN_GROUP_SIZE + [60000.0] + [400000.0] + [None]
    ads = made_up_ads(readings)
    assert mileage_band_counts(ads) == {
        'selected': 23, 'no_odometer': 1, 'outside_range': 1, 'in_small_bands': 1,
        'small_bands': 1, 'represented': 20,
    }
    assert band_chart_caption(ads) == (
        '20 of 23 selected ads are represented in this chart. 1 has no odometer reading. '
        '1 shows more than 300,000 miles (4.5% of the ads with a reading) and is outside this view. '
        '1 is in 1 mileage band with fewer than 20 ads, which is not drawn.'
    )
    assert scatter_caption(ads, full_range=True) == (
        '22 of 23 selected ads are plotted, one point each. 1 has no odometer reading.'
    )


def test_median_line_breaks_where_a_band_is_not_drawn(ads):
    # the "other" type has drawn bands on both sides of one that is not drawn
    other = filter_ads(ads, 'other')
    enough = median_price_by_mileage(other)['enough'].tolist()
    assert enough[:7] == [False, False, True, True, True, False, True]
    line = charts.mileage_bands(other).data[1]
    assert line.connectgaps is False
    assert len(line.y) == 12
    assert [value is not None and not pd.isna(value) for value in line.y] == enough
    # the bars are drawn only for the same bands
    assert len(charts.mileage_bands(other).data[0].x) == sum(enough)


def test_median_line_with_a_made_up_gap():
    readings = [10000.0] * MIN_GROUP_SIZE + [40000.0] * 3 + [60000.0] * MIN_GROUP_SIZE
    line = charts.mileage_bands(made_up_ads(readings)).data[1]
    assert not pd.isna(line.y[0]) and pd.isna(line.y[1]) and not pd.isna(line.y[2])
    assert line.connectgaps is False


def test_charts_are_built_for_large_and_small_selections(ads):
    selected = filter_ads(ads, hide_extremes=True)
    price_chart = charts.price_histogram(selected, CONDITION_ORDER, CONDITION_COLORS)
    assert [trace.name for trace in price_chart.data] == CONDITION_ORDER
    assert len(charts.mileage_bands(selected).data[1].x) == 12
    assert len(charts.mileage_bands(selected, full_range=True).data[1].x) == 13

    buses = filter_ads(ads, 'bus')
    plotted, _ = mileage_view(buses)
    scatter = charts.mileage_scatter(plotted, 'condition', CONDITION_ORDER, CONDITION_COLORS)
    assert sum(len(trace.x) for trace in scatter.data) == 23
    # only the conditions that occur get a trace, in the fixed order
    names = [trace.name for trace in charts.price_histogram(buses, CONDITION_ORDER, CONDITION_COLORS).data]
    assert names == [condition for condition in CONDITION_ORDER if condition in set(buses['condition'])]
    assert len(charts.days_listed_histogram(buses).data) == 1


def page_text(app):
    """Everything the app wrote through st.html: answers, notes, notices and the summary row."""
    return ' '.join(html.value for html in app.html)


def test_app_runs_and_reports_ads_left_out():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file('app.py', default_timeout=60).run()
    assert not app.exception
    page = page_text(app)
    assert 'May 2018 through April 2019' in page
    assert 'Median mileage' in page
    assert 'Half of the 50,147 ads asked $9,200 or less.' in page
    assert '42,172 of 50,147 selected ads are represented in this chart.' in page
    assert '7,689 have no odometer reading' in page
    assert '286 show more than 300,000 miles (0.7% of the ads with a reading)' in page

    app.pills[0].select('SUV').run()
    assert not app.exception
    assert 'Half of the 12,036 SUV ads asked' in page_text(app)


def test_app_counts_follow_the_chart_that_is_shown():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file('app.py', default_timeout=60).run()
    app.pills[0].select('offroad').run()
    assert '101 of 208 selected ads are represented in this chart.' in page_text(app)
    assert '81 are in 9 mileage bands with fewer than 20 ads' in page_text(app)

    app.segmented_control[0].select('Individual ads').run()
    assert not app.exception
    assert '182 of 208 selected ads are plotted, one point each.' in page_text(app)
    assert 'mileage bands with fewer than 20 ads' not in page_text(app)


def test_app_switches_to_individual_ads_when_no_band_can_be_drawn():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file('app.py', default_timeout=60).run()
    control = app.segmented_control[0]
    assert control.value == 'Median by mileage band' and not control.disabled

    app.pills[0].select('bus').run()
    assert not app.exception
    control = app.segmented_control[0]
    assert control.value == 'Individual ads' and control.disabled
    page = page_text(app)
    assert 'Only 24 ads are selected' in page
    assert 'Median by mileage band is not available for this selection' in page
    assert '23 of 24 selected ads are plotted, one point each. 1 has no odometer reading.' in page

    # the earlier choice comes back when a selection supports it
    app.pills[0].select('SUV').run()
    control = app.segmented_control[0]
    assert control.value == 'Median by mileage band' and not control.disabled

    # a deliberate choice of the individual ads survives a trip through the bus ads
    app.segmented_control[0].select('Individual ads').run()
    app.pills[0].select('bus').run()
    app.pills[0].select('SUV').run()
    assert not app.exception
    assert app.segmented_control[0].value == 'Individual ads'


def test_app_other_controls():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file('app.py', default_timeout=60).run()
    # the full mileage range, the individual ads and the fuel colors
    app.toggle[1].set_value(True).run()
    assert not app.exception
    assert '42,458 of 50,147 selected ads are represented in this chart.' in page_text(app)
    app.segmented_control[0].select('Individual ads').run()
    app.checkbox[0].check().run()
    assert not app.exception
    assert '42,458 of 50,147 selected ads are plotted, one point each.' in page_text(app)

    # showing extreme prices brings every ad back
    app.toggle[0].set_value(False).run()
    assert not app.exception
    assert any('Ads selected: 51,525 of 51,525' in text.value for text in app.markdown)
