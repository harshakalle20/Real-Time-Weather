import pytest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, Mock
from app import create_app
from config import Config
from app.services.weather_service import WeatherServiceError, get_current_weather
from app.routes.api import aggregate_forecast_by_day

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    WTF_CSRF_ENABLED = False
    WEATHER_API_KEY = 'test-key'

@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.test_client() as client:
        yield client

def test_initial_template_has_distinct_default_theme_and_versioned_css(client):
    response = client.get('/')

    assert response.status_code == 200
    assert b'data-weather="default"' in response.data
    assert b'css/style.css?v=20261212' in response.data

def test_api_missing_city(client):
    """Test that the API returns an error if no city is provided."""
    response = client.get('/api/weather')
    assert response.status_code == 400
    assert b'City is required' in response.data

def test_api_invalid_city(client):
    """Test the API behavior when the service returns None (City not found)."""
    # We use @patch to fake the weather service so we don't make a real API call
    with patch('app.routes.api.get_current_weather', return_value=None), \
         patch('app.routes.api.get_forecast', return_value=None):
        
        response = client.get('/api/weather?city=FakeCity123')
        assert response.status_code == 404
        assert b'City not found' in response.data

def test_api_reports_weather_provider_errors(client):
    message = "Weather API key is invalid or inactive. Check WEATHER_API_KEY in .env."
    with patch(
        'app.routes.api.get_current_weather',
        side_effect=WeatherServiceError(message),
    ):
        response = client.get('/api/weather?city=London')

    assert response.status_code == 502
    assert message.encode() in response.data

def test_weather_service_reports_invalid_api_key():
    app = create_app(TestConfig)
    provider_response = Mock(status_code=401)

    with app.app_context(), patch(
        'app.services.weather_service.requests.get',
        return_value=provider_response,
    ):
        with pytest.raises(WeatherServiceError, match="API key is invalid"):
            get_current_weather('London')

def test_api_valid_city(client):
    """Test the API when a valid city is searched."""
    fake_current = {'name': 'London', 'main': {'temp': 15}}
    fake_forecast = {
        'city': {'timezone': 0},
        'list': [
            {
                'dt': 1735689600 + (i * 10800),
                'main': {'temp': 10 + i % 4, 'temp_min': 9 + i % 4, 'temp_max': 12 + i % 4, 'humidity': 60 + i % 3},
                'weather': [{'main': 'Clear', 'description': 'clear sky', 'icon': '01d'}],
                'wind': {'speed': 2 + i % 3},
            }
            for i in range(40)
        ],
    }

    with patch('app.routes.api.get_current_weather', return_value=fake_current), \
         patch('app.routes.api.get_forecast', return_value=fake_forecast):
        
        response = client.get('/api/weather?city=London')
        assert response.status_code == 200
        json_data = response.get_json()
        
        assert json_data['current']['name'] == 'London'
        assert len(json_data['forecast']) == 5 # Ensure we only return 5 days


def forecast_record(day, hour, temperature, humidity=None, wind=None, condition='Clear'):
    dt = int(datetime(day[0], day[1], day[2], hour, tzinfo=timezone.utc).timestamp())
    main = {'temp': temperature, 'temp_min': temperature - 2, 'temp_max': temperature + 2}
    if humidity is not None:
        main['humidity'] = humidity
    record = {
        'dt': dt,
        'main': main,
        'weather': [{'main': condition, 'description': condition.lower(), 'icon': '01d'}],
        'wind': {},
    }
    if wind is not None:
        record['wind']['speed'] = wind
    return record


def test_aggregates_by_day_with_high_low_midday_condition_and_averages():
    records = [
        forecast_record((2024, 1, 10), 0, 8, 40, 2),
        forecast_record((2024, 1, 10), 12, 14, 50, 4, 'Clouds'),
        forecast_record((2024, 1, 10), 18, 11, 60, 6),
    ]

    result = aggregate_forecast_by_day({'city': {'timezone': 0}, 'list': records})

    assert len(result) == 1
    day = result[0]
    assert day['local_date'] == '2024-01-10'
    assert day['main']['temp_max'] == 16
    assert day['main']['temp_min'] == 6
    assert day['main']['humidity'] == 50
    assert day['wind']['speed'] == 4
    assert day['weather'][0]['main'] == 'Clouds'


def test_timezone_offset_moves_provider_times_across_local_date_boundaries():
    records = [
        forecast_record((2024, 1, 1), 22, 10, 70, 3),
        forecast_record((2024, 1, 1), 12, 12, 50, 5),
    ]

    result = aggregate_forecast_by_day(
        {'city': {'timezone': 7200}, 'list': records},
    )

    dates = [day['local_date'] for day in result]
    assert dates == ['2024-01-01', '2024-01-02']


def test_grouping_supports_missing_optional_humidity_and_wind():
    records = [
        forecast_record((2024, 2, 1), 9, 10),
        forecast_record((2024, 2, 1), 15, 12),
    ]

    day = aggregate_forecast_by_day({'city': {'timezone': 0}, 'list': records})[0]

    assert 'humidity' not in day['main']
    assert day['wind'].get('speed') is None


def test_returns_no_more_than_five_sorted_local_dates():
    records = []
    for day in range(1, 8):
        records.append(forecast_record((2024, 3, day), 12, 10 + day))
    records.reverse()

    result = aggregate_forecast_by_day({'city': {'timezone': 0}, 'list': records})

    assert len(result) == 5
    assert [day['local_date'] for day in result] == [
        '2024-03-01',
        '2024-03-02',
        '2024-03-03',
        '2024-03-04',
        '2024-03-05',
    ]