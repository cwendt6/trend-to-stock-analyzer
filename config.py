# config.py
import os

# Database settings
DATABASE_PATH = os.path.join("data", "free_trend_mapping.db")

# Rate limiting (requests per hour)
GOOGLE_TRENDS_LIMIT = 100
NEWS_RSS_LIMIT = 50

# Analysis settings
MAX_COMPANIES_TO_ANALYZE = 5
DEFAULT_TREND_TIMEFRAME = "today 1-m"  # Google Trends timeframe

# Logging
LOG_LEVEL = "INFO"
LOG_FILE = os.path.join("logs", "trend_analyzer.log")

# Auto-discovery settings
AUTO_DISCOVERY_LIMIT = 5
AUTO_DISCOVERY_INTERVAL = 6  # hours