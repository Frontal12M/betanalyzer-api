import os

ODDS_API_KEY = os.environ.get("ODDS_API_KEY", "TU_API_KEY_AQUI")
ODDS_API_BASE = "https://api.the-odds-api.com/v4"
ODDS_REGIONS = "us"
ODDS_MARKETS = "h2h,spreads,totals"

FOOTBALL_API_KEY = os.environ.get("FOOTBALL_API_KEY", "TU_API_KEY_AQUI")
FOOTBALL_API_BASE = "https://v3.football.api-sports.io"

FOOTBALL_LEAGUES = {
    "laliga": 140,
    "premier": 39,
    "seriea": 135,
    "bundesliga": 78,
    "ligue1": 61,
    "ligamx": 262,
    "champions": 2,
}

CACHE_TTL_LIVE = 60
CACHE_TTL_UPCOMING = 300
CACHE_TTL_ODDS = 300

PORT = int(os.environ.get("PORT", 5000))
FRONTEND_URL = os.environ.get("FRONTEND_URL", "*")

SPORTS = {
    "nfl": "americanfootball_nfl",
    "nba": "basketball_nba",
    "nhl": "icehockey_nhl",
    "mlb": "baseball_mlb",
    "mls": "soccer_usa_mls",
    "ligamx": "soccer_mexico_ligamx",
    "laliga": "soccer_spain_la_liga",
    "premier": "soccer_epl",
    "seriea": "soccer_italy_serie_a",
    "bundesliga": "soccer_germany_bundesliga",
    "champions": "soccer_uefa_champs_league",
}
