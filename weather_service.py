import requests
from flask import current_app
from app.extensions import cache

class WeatherServiceError(Exception):
    def __init__(self, message, status_code=502):
        super().__init__(message)
        self.status_code = status_code

def _fetch_weather(endpoint, city):
    api_key = current_app.config.get('WEATHER_API_KEY')
    if not api_key:
        raise WeatherServiceError(
            "Weather API key is not configured. Set WEATHER_API_KEY in .env.",
            status_code=503,
        )

    url = f"https://api.openweathermap.org/data/2.5/{endpoint}"
    try:
        response = requests.get(
            url,
            params={"q": city, "appid": api_key, "units": "metric"},
            timeout=5,
        )
    except requests.exceptions.RequestException as error:
        raise WeatherServiceError(
            "Could not reach the weather provider. Please try again later."
        ) from error

    if response.status_code == 404:
        return None
    if response.status_code == 401:
        raise WeatherServiceError(
            "Weather API key is invalid or inactive. Check WEATHER_API_KEY in .env."
        )
    if response.status_code != 200:
        raise WeatherServiceError(
            f"Weather provider request failed (HTTP {response.status_code})."
        )

    try:
        return response.json()
    except ValueError as error:
        raise WeatherServiceError("Weather provider returned an invalid response.") from error

@cache.memoize(timeout=600)
def get_current_weather(city):
    return _fetch_weather("weather", city)

@cache.memoize(timeout=600)
def get_forecast(city):
    return _fetch_weather("forecast", city)