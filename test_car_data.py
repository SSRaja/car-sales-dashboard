import pandas as pd
import pytest

from car_data import (
    CONDITION_COLORS,
    CONDITION_ORDER,
    FUEL_COLORS,
    FUEL_ORDER,
    count_missing,
    filter_ads,
    load_ads,
    prepare,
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


def test_app_runs_and_reports_ads_left_out():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file('app.py', default_timeout=60).run()
    assert not app.exception
    captions = [caption.value for caption in app.caption]
    assert any('7,689 have no odometer reading' in caption for caption in captions)

    app.selectbox[0].select('SUV').run()
    assert not app.exception
