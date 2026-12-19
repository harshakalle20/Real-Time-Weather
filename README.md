# 🌦️ Real-Time Weather Dashboard

An advanced, full-stack **Real-Time Weather Application** built with Python (Flask) and Vanilla JavaScript. It fetches current weather and a 5-day forecast from OpenWeatherMap, with user authentication, search history, caching, and API rate limiting.

## ✨ Features
- **Current Weather & 5-Day Forecast**: Real-time data from OpenWeatherMap API.
- **User Authentication**: Secure registration, login, and logout using Flask-Login and password hashing.
- **Personal Search History**: Logged-in users can view and click their last 5 searched cities (stored in SQLite).
- **Caching (10 min)**: Uses Flask-Caching so repeated searches don't waste API calls.
- **Rate Limiting**: Protects the API from spam (max 10 requests per minute per user).
- **Responsive UI**: Dark-mode glassmorphism design with FontAwesome icons and Google Fonts.
- **Automated Tests**: Unit tests for authentication and weather API endpoints using pytest.

## 🛠️ Tech Stack
| Layer | Technology |
|-------|-------------|
| **Backend** | Python, Flask, Flask-SocketIO |
| **Database** | SQLite, Flask-SQLAlchemy |
| **Auth** | Flask-Login, Werkzeug password hashing |
| **Performance** | Flask-Caching, Flask-Limiter |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (Fetch API) |
| **Testing** | Pytest, unittest.mock |

## 🚀 How to Run Locally

1. **Clone the repository:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/weather_app.git
   cd weather_app
