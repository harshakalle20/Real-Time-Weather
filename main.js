async function getWeather(cityFromHistory = null) {
    const cityInput = document.getElementById('cityInput');
    const city = cityFromHistory || cityInput.value.trim();
    
    if (!city) return;

    // If they clicked a history item, update the input box
    if (cityFromHistory) cityInput.value = cityFromHistory;

    const errorMsg = document.getElementById('errorMsg');
    const weatherInfo = document.getElementById('weatherInfo');
    const forecastSection = document.getElementById('forecastSection');
    const forecastGrid = document.getElementById('forecastGrid');

    errorMsg.innerText = "";
    setWeatherTheme("default");
    
    try {
        const response = await fetch(`/api/weather?city=${encodeURIComponent(city)}`);
        const data = await response.json();

        if (!response.ok) throw new Error(data.error || "City not found");

        // Update Current Weather
        const condition = data.current.weather?.[0];
        document.getElementById('cityName').innerText = `${data.current.name}, ${data.current.sys?.country || ''}`.trim();
        document.getElementById('temperature').innerText = `${Math.round(data.current.main.temp)}°C`;
        document.getElementById('description').innerText = condition?.description || "Weather unavailable";
        const weatherIcon = document.getElementById('weatherIcon');
        weatherIcon.src = condition?.icon
            ? `https://openweathermap.org/img/wn/${condition.icon}@2x.png`
            : "";
        weatherIcon.alt = condition?.description ? `${condition.description} weather icon` : "";
        
        document.getElementById('humidity').innerText = `${data.current.main.humidity}%`;
        document.getElementById('windSpeed').innerText = `${data.current.wind.speed} m/s`;
        document.getElementById('feelsLike').innerText = `${Math.round(data.current.main.feels_like)}°C`;

        weatherInfo.classList.remove('hidden');
        setWeatherTheme(condition?.main);

        // Update 5-Day Forecast
        forecastGrid.innerHTML = '';
        data.forecast.slice(0, 5).forEach((item, index) => {
            const localDate = item.local_date;
            const date = localDate
                ? new Date(`${localDate}T12:00:00Z`)
                : new Date(item.dt * 1000);
            const forecastCondition = item.weather?.[0];
            const card = document.createElement('article');
            card.className = 'forecast-item';

            const weekday = document.createElement('p');
            weekday.className = 'forecast-weekday';
            weekday.textContent = date.toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' });

            const dateLabel = document.createElement('time');
            dateLabel.className = 'forecast-date';
            dateLabel.dateTime = localDate || date.toISOString().slice(0, 10);
            dateLabel.textContent = date.toLocaleDateString('en-US', {
                month: 'short',
                day: 'numeric',
                timeZone: 'UTC'
            });

            const icon = document.createElement('img');
            icon.src = forecastCondition?.icon
                ? `https://openweathermap.org/img/wn/${forecastCondition.icon}.png`
                : "";
            icon.alt = forecastCondition?.description
                ? `${forecastCondition.description} weather icon`
                : "";

            const conditionLabel = document.createElement('p');
            conditionLabel.className = 'forecast-condition';
            conditionLabel.textContent = forecastCondition?.description || "Unavailable";

            const temp = document.createElement('h4');
            temp.className = 'forecast-temperature';
            temp.innerHTML = `<span>${Math.round(item.main.temp_max)}°</span><small>${Math.round(item.main.temp_min)}°</small>`;

            const metrics = document.createElement('div');
            metrics.className = 'forecast-metrics';

            const humidity = document.createElement('span');
            humidity.innerHTML = `<i class="fa-solid fa-droplet" aria-hidden="true"></i> ${item.main.humidity ?? item.humidity ?? '—'}%`;
            const wind = document.createElement('span');
            const windValue = item.wind?.speed ?? item.wind_speed ?? item.avg_wind_speed;
            wind.innerHTML = `<i class="fa-solid fa-wind" aria-hidden="true"></i> ${windValue == null ? '—' : `${windValue} m/s`}`;
            metrics.append(humidity, wind);

            card.append(weekday, dateLabel, icon, conditionLabel, temp, metrics);
            forecastGrid.appendChild(card);
        });
        forecastSection.classList.remove('hidden');

    } catch (error) {
        errorMsg.innerText = error.message;
        weatherInfo.classList.add('hidden');
        forecastSection.classList.add('hidden');
        forecastGrid.innerHTML = '';
        setWeatherTheme("default");
    }
}

function setWeatherTheme(condition) {
    const themes = {
        Clear: "clear",
        Clouds: "clouds",
        Rain: "rain",
        Drizzle: "rain",
        Snow: "snow",
        Thunderstorm: "thunderstorm",
        Mist: "atmosphere",
        Smoke: "atmosphere",
        Haze: "atmosphere",
        Dust: "atmosphere",
        Fog: "atmosphere",
        Sand: "atmosphere",
        Ash: "atmosphere",
        Squall: "atmosphere",
        Tornado: "atmosphere"
    };
    document.body.dataset.weather = themes[condition] || "default";
}

function searchFromHistory(city) {
    getWeather(city);
}

// Allow pressing "Enter" to search
document.getElementById('cityInput').addEventListener('keypress', function (e) {
    if (e.key === 'Enter') getWeather();
});