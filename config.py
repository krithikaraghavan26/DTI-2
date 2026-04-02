import os
from datetime import timedelta

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///marketpulse.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=7)
    CORS_ORIGINS = "*"  # Allow all for college project

    # Stock update interval — 30s minimum to avoid yfinance rate limits
    UPDATE_INTERVAL = 30

    DEFAULT_STOCKS = [
        'AAPL', 'GOOGL', 'MSFT', 'TSLA', 'META',
        'AMZN', 'NVDA', 'NFLX', 'JPM', 'V', 'UNH', 'BRK-B'
    ]
    INDIAN_INDICES = [
        ('^BSESN', 'SENSEX'),
        ('^NSEI', 'NIFTY 50'),
        ('^CNXIT', 'NIFTY IT'),
        ('^NSEBANK', 'BANKNIFTY'),
        ('INDIAVIX.NS', 'INDIAVIX')
    ]