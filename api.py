from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta, timezone
import math
from flask_login import current_user
from app.extensions import db, limiter
from app.services.weather_service import (
    WeatherServiceError,
    get_current_weather,
    get_forecast,
)
from app.models import SearchHistory

api_bp = Blueprint('api', __name__)


def aggregate_forecast_by_day(forecast, timezone_offset=None):
    """Aggregate provider 3-hour records into at most five local calendar days."""
    if isinstance(forecast, dict):
        records = forecast.get('list')
        if not isinstance(records, list):
            return []
        if timezone_offset is None:
            timezone_offset = forecast.get('city', {}).get('timezone', 0) if isinstance(forecast.get('city'), dict) else 0
    elif isinstance(forecast, list):
        records = forecast
    else:
        return []
    try:
        offset_seconds = int(timezone_offset)
    except (TypeError, ValueError):
        offset_seconds = 0

    grouped = {}
    midday = timedelta(hours=12)

    for record in records:
        if not isinstance(record, dict):
            continue
        dt = record.get('dt')
        if not isinstance(dt, (int, float)) or isinstance(dt, bool):
            continue

        try:
            local_time = datetime.fromtimestamp(dt, timezone.utc).replace(tzinfo=None) + timedelta(seconds=offset_seconds)
        except (OverflowError, OSError, ValueError):
            continue
        local_date = local_time.date().isoformat()
        grouped.setdefault(local_date, []).append((local_time, record))

    daily = []
    for local_date in sorted(grouped)[:5]:
        day_records = grouped[local_date]
        temperatures = []
        for _, record in day_records:
            main = record.get('main')
            if not isinstance(main, dict):
                continue
            for key in ('temp_max', 'temp_min', 'temp'):
                value = main.get(key)
                if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
                    temperatures.append(value)

        if not temperatures:
            continue

        representative, representative_record = min(
            day_records,
            key=lambda pair: abs(pair[0] - datetime.combine(pair[0].date(), datetime.min.time()) - midday),
        )

        humidities = []
        wind_speeds = []
        for _, record in day_records:
            main = record.get('main')
            if isinstance(main, dict):
                humidity = main.get('humidity')
                if isinstance(humidity, (int, float)) and not isinstance(humidity, bool) and math.isfinite(humidity):
                    humidities.append(humidity)
            wind = record.get('wind')
            if isinstance(wind, dict):
                speed = wind.get('speed')
                if isinstance(speed, (int, float)) and not isinstance(speed, bool) and math.isfinite(speed):
                    wind_speeds.append(speed)

        main_by_record = representative_record.get('main')
        main_by_record = dict(main_by_record) if isinstance(main_by_record, dict) else {}

        highs = []
        lows = []
        fallback_temps = []
        for _, record in day_records:
            main = record.get('main')
            if not isinstance(main, dict):
                continue
            high = main.get('temp_max')
            low = main.get('temp_min')
            temp = main.get('temp')
            if isinstance(high, (int, float)) and not isinstance(high, bool):
                highs.append(high)
            if isinstance(low, (int, float)) and not isinstance(low, bool):
                lows.append(low)
            if isinstance(temp, (int, float)) and not isinstance(temp, bool):
                fallback_temps.append(temp)

        high = max(highs) if highs else (max(fallback_temps) if fallback_temps else None)
        low = min(lows) if lows else (min(fallback_temps) if fallback_temps else None)
        if high is None or low is None:
            continue

        avg_humidity = round(sum(humidities) / len(humidities), 1) if humidities else None
        avg_wind = round(sum(wind_speeds) / len(wind_speeds), 1) if wind_speeds else None
        main_by_record.update({
            'temp': main_by_record.get('temp', representative_record.get('main', {}).get('temp', round((high + low) / 2, 1))),
            'temp_max': high,
            'temp_min': low,
        })
        if avg_humidity is not None:
            main_by_record['humidity'] = avg_humidity

        wind = dict(representative_record.get('wind')) if isinstance(representative_record.get('wind'), dict) else {}
        if avg_wind is not None:
            wind['speed'] = avg_wind

        item = {
            'dt': representative_record.get('dt'),
            'local_date': local_date,
            'main': main_by_record,
            'weather': representative_record.get('weather', []),
            'wind': wind,
        }
        if avg_humidity is not None:
            item['humidity'] = avg_humidity
            item['avg_humidity'] = avg_humidity
        if avg_wind is not None:
            item['wind_speed'] = avg_wind
            item['avg_wind_speed'] = avg_wind
        daily.append(item)

    return daily


_aggregate_forecast_by_day = aggregate_forecast_by_day

@api_bp.route('/weather', methods=['GET'])
@limiter.limit("10 per minute") # Prevent spam
def weather():
    city = request.args.get('city')
    if not city:
        return jsonify({"error": "City is required"}), 400

    try:
        current = get_current_weather(city)
        forecast = get_forecast(city)
    except WeatherServiceError as error:
        return jsonify({"error": str(error)}), error.status_code

    if not current or not forecast:
        return jsonify({"error": "City not found. Please check the spelling."}), 404

    # Save to database if user is logged in
    if current_user.is_authenticated:
        new_search = SearchHistory(city_name=city, user_id=current_user.id)
        db.session.add(new_search)
        db.session.commit()

    forecast_list = aggregate_forecast_by_day(forecast)

    return jsonify({
        "current": current,
        "forecast": forecast_list
    })