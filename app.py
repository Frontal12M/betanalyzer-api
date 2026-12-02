from flask import Flask, jsonify, request
from flask_cors import CORS
import requests
import time
from datetime import datetime, timezone
from config import *

app = Flask(__name__)
CORS(app, origins=FRONTEND_URL)

cache = {}

def get_cached(key, ttl):
    if key in cache:
        data, timestamp = cache[key]
        if time.time() - timestamp < ttl:
            return data
    return None

def set_cache(key, data):
    cache[key] = (data, time.time())

# =============================================================
# LIVE GAMES - ALL SPORTS (API-Sports unified key)
# =============================================================

LIVE_APIS = {
    "nba": "https://v2.nba.api-sports.io/games",
    "nhl": "https://v1.hockey.api-sports.io/games",
    "nfl": "https://v1.american-football.api-sports.io/games",
    "football": "https://v3.football.api-sports.io/fixtures",
}

@app.route("/api/live/all")
def get_all_live():
    cache_key = "live_all"
    cached = get_cached(cache_key, CACHE_TTL_LIVE)
    if cached:
        return jsonify(cached)
    headers = {"x-apisports-key": FOOTBALL_API_KEY}
    all_games = []
    # NBA live
    try:
        resp = requests.get(LIVE_APIS["nba"], headers=headers, params={"live": "all"}, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            for g in data.get("response", []):
                scores = g.get("scores", {})
                teams = g.get("teams", {})
                status = g.get("status", {})
                home_score = 0
                away_score = 0
                if scores.get("home") and scores["home"].get("total") is not None:
                    home_score = scores["home"]["total"]
                if scores.get("away") and scores["away"].get("total") is not None:
                    away_score = scores["away"]["total"]
                quarter = status.get("short", "")
                clock = status.get("timer") or ""
                if status.get("long") == "Halftime":
                    quarter = "HT"
                    clock = ""
                all_games.append({"sport": "nba", "home": teams.get("home", {}).get("code", ""), "away": teams.get("away", {}).get("code", ""), "homeFull": teams.get("home", {}).get("name", ""), "awayFull": teams.get("away", {}).get("name", ""), "homeScore": home_score, "awayScore": away_score, "period": quarter, "clock": str(clock), "homeLogo": teams.get("home", {}).get("logo", ""), "awayLogo": teams.get("away", {}).get("logo", "")})
    except Exception:
        pass
    # NHL live
    try:
        resp = requests.get(LIVE_APIS["nhl"], headers=headers, params={"live": "all"}, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            for g in data.get("response", []):
                scores = g.get("scores", {})
                teams = g.get("teams", {})
                status = g.get("periods", {})
                periods_str = g.get("status", {}).get("short", "")
                timer = g.get("timer") or ""
                all_games.append({"sport": "nhl", "home": teams.get("home", {}).get("name", "")[:3].upper(), "away": teams.get("away", {}).get("name", "")[:3].upper(), "homeFull": teams.get("home", {}).get("name", ""), "awayFull": teams.get("away", {}).get("name", ""), "homeScore": scores.get("home") or 0, "awayScore": scores.get("away") or 0, "period": periods_str, "clock": str(timer), "homeLogo": teams.get("home", {}).get("logo", ""), "awayLogo": teams.get("away", {}).get("logo", "")})
    except Exception:
        pass
    # NFL live
    try:
        resp = requests.get(LIVE_APIS["nfl"], headers=headers, params={"live": "all"}, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            for g in data.get("response", []):
                scores = g.get("scores", {})
                teams = g.get("teams", {})
                game_info = g.get("game", {})
                status = game_info.get("status", {})
                all_games.append({"sport": "nfl", "home": teams.get("home", {}).get("code", ""), "away": teams.get("away", {}).get("code", ""), "homeFull": teams.get("home", {}).get("name", ""), "awayFull": teams.get("away", {}).get("name", ""), "homeScore": scores.get("home", {}).get("total") or 0, "awayScore": scores.get("away", {}).get("total") or 0, "period": status.get("short", ""), "clock": str(status.get("timer", "")), "homeLogo": teams.get("home", {}).get("logo", ""), "awayLogo": teams.get("away", {}).get("logo", "")})
    except Exception:
        pass
    # Football live
    try:
        resp = requests.get(LIVE_APIS["football"], headers=headers, params={"live": "all"}, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            for fix in data.get("response", []):
                league = fix.get("league", {})
                teams = fix.get("teams", {})
                goals = fix.get("goals", {})
                status = fix.get("fixture", {}).get("status", {})
                elapsed = status.get("elapsed") or ""
                short = status.get("short", "")
                if short == "HT":
                    period_str = "HT"
                else:
                    period_str = str(elapsed) + "'"
                all_games.append({"sport": "football", "home": teams.get("home", {}).get("name", "")[:3].upper(), "away": teams.get("away", {}).get("name", "")[:3].upper(), "homeFull": teams.get("home", {}).get("name", ""), "awayFull": teams.get("away", {}).get("name", ""), "homeScore": goals.get("home") or 0, "awayScore": goals.get("away") or 0, "period": period_str, "clock": "", "league": league.get("name", ""), "homeLogo": teams.get("home", {}).get("logo", ""), "awayLogo": teams.get("away", {}).get("logo", "")})
    except Exception:
        pass
    result = {"games": all_games, "count": len(all_games)}
    set_cache(cache_key, result)
    return jsonify(result)

# =============================================================
# ODDS - The Odds API
# =============================================================

@app.route("/api/odds/<sport>")
def get_odds(sport):
    if sport not in SPORTS:
        return jsonify({"error": f"Deporte '{sport}' no soportado"}), 400
    cache_key = f"odds_{sport}"
    cached = get_cached(cache_key, CACHE_TTL_ODDS)
    if cached:
        return jsonify(cached)
    try:
        url = f"{ODDS_API_BASE}/sports/{SPORTS[sport]}/odds"
        params = {"apiKey": ODDS_API_KEY, "regions": ODDS_REGIONS, "markets": ODDS_MARKETS, "oddsFormat": "american"}
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        games = []
        for game in data:
            processed = {"id": game.get("id"), "sport": sport, "home": game.get("home_team"), "away": game.get("away_team"), "start_time": game.get("commence_time"), "bookmakers": []}
            for bookmaker in game.get("bookmakers", [])[:3]:
                bk = {"name": bookmaker.get("title"), "markets": {}}
                for market in bookmaker.get("markets", []):
                    mk = {"key": market.get("key"), "outcomes": []}
                    for outcome in market.get("outcomes", []):
                        mk["outcomes"].append({"name": outcome.get("name"), "price": outcome.get("price"), "point": outcome.get("point")})
                    bk["markets"][market.get("key")] = mk
                processed["bookmakers"].append(bk)
            games.append(processed)
        result = {"sport": sport, "games": games, "count": len(games)}
        set_cache(cache_key, result)
        return jsonify(result)
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/odds/all")
def get_all_odds():
    cache_key = "odds_all"
    cached = get_cached(cache_key, CACHE_TTL_ODDS)
    if cached:
        return jsonify(cached)
    all_games = []
    for sport_key in SPORTS:
        try:
            url = f"{ODDS_API_BASE}/sports/{SPORTS[sport_key]}/odds"
            params = {"apiKey": ODDS_API_KEY, "regions": ODDS_REGIONS, "markets": "h2h", "oddsFormat": "american"}
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                for game in data:
                    all_games.append({"sport": sport_key, "home": game.get("home_team"), "away": game.get("away_team"), "start_time": game.get("commence_time"), "odds": _extract_best_odds(game)})
        except Exception:
            continue
    result = {"games": all_games, "count": len(all_games)}
    set_cache(cache_key, result)
    return jsonify(result)

def _extract_best_odds(game):
    best = {"home": None, "away": None, "draw": None}
    for bk in game.get("bookmakers", []):
        for market in bk.get("markets", []):
            if market.get("key") == "h2h":
                for outcome in market.get("outcomes", []):
                    name = outcome.get("name")
                    price = outcome.get("price")
                    if name == game.get("home_team"):
                        if best["home"] is None or price > best["home"]:
                            best["home"] = price
                    elif name == game.get("away_team"):
                        if best["away"] is None or price > best["away"]:
                            best["away"] = price
                    elif name == "Draw":
                        if best["draw"] is None or price > best["draw"]:
                            best["draw"] = price
    return best

# =============================================================
# FOOTBALL SPECIFIC
# =============================================================

@app.route("/api/football/live")
def get_football_live():
    cache_key = "football_live"
    cached = get_cached(cache_key, CACHE_TTL_LIVE)
    if cached:
        return jsonify(cached)
    try:
        headers = {"x-apisports-key": FOOTBALL_API_KEY}
        resp = requests.get(f"{FOOTBALL_API_BASE}/fixtures", headers=headers, params={"live": "all"}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        games = []
        for fix in data.get("response", []):
            league = fix.get("league", {})
            teams = fix.get("teams", {})
            goals = fix.get("goals", {})
            status = fix.get("fixture", {}).get("status", {})
            games.append({"id": fix.get("fixture", {}).get("id"), "league": league.get("name"), "league_id": league.get("id"), "country": league.get("country"), "home": teams.get("home", {}).get("name"), "away": teams.get("away", {}).get("name"), "home_goals": goals.get("home"), "away_goals": goals.get("away"), "status": status.get("short"), "elapsed": status.get("elapsed")})
        result = {"games": games, "count": len(games)}
        set_cache(cache_key, result)
        return jsonify(result)
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/football/upcoming/<league>")
def get_football_upcoming(league):
    if league not in FOOTBALL_LEAGUES:
        return jsonify({"error": f"Liga '{league}' no soportada"}), 400
    cache_key = f"football_upcoming_{league}"
    cached = get_cached(cache_key, CACHE_TTL_UPCOMING)
    if cached:
        return jsonify(cached)
    try:
        headers = {"x-apisports-key": FOOTBALL_API_KEY}
        resp = requests.get(f"{FOOTBALL_API_BASE}/fixtures", headers=headers, params={"league": FOOTBALL_LEAGUES[league], "season": 2026, "next": 10}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        games = []
        for fix in data.get("response", []):
            teams = fix.get("teams", {})
            fixture = fix.get("fixture", {})
            games.append({"id": fixture.get("id"), "date": fixture.get("date"), "home": teams.get("home", {}).get("name"), "away": teams.get("away", {}).get("name"), "venue": fixture.get("venue", {}).get("name")})
        result = {"league": league, "games": games, "count": len(games)}
        set_cache(cache_key, result)
        return jsonify(result)
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/football/standings/<league>")
def get_football_standings(league):
    if league not in FOOTBALL_LEAGUES:
        return jsonify({"error": f"Liga '{league}' no soportada"}), 400
    cache_key = f"football_standings_{league}"
    cached = get_cached(cache_key, CACHE_TTL_UPCOMING)
    if cached:
        return jsonify(cached)
    try:
        headers = {"x-apisports-key": FOOTBALL_API_KEY}
        resp = requests.get(f"{FOOTBALL_API_BASE}/standings", headers=headers, params={"league": FOOTBALL_LEAGUES[league], "season": 2026}, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        standings = []
        for entry in data.get("response", []):
            for group in entry.get("league", {}).get("standings", []):
                for team in group:
                    standings.append({"rank": team.get("rank"), "team": team.get("team", {}).get("name"), "points": team.get("points"), "played": team.get("all", {}).get("played"), "won": team.get("all", {}).get("win"), "drawn": team.get("all", {}).get("draw"), "lost": team.get("all", {}).get("lose"), "form": team.get("form")})
        result = {"league": league, "standings": standings}
        set_cache(cache_key, result)
        return jsonify(result)
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

# =============================================================
# ANALYSIS
# =============================================================

@app.route("/api/analysis/<sport>")
def get_analysis(sport):
    if sport not in SPORTS and sport != "all":
        return jsonify({"error": f"Deporte '{sport}' no soportado"}), 400
    sports_to_check = list(SPORTS.keys()) if sport == "all" else [sport]
    picks = []
    for s in sports_to_check:
        try:
            url = f"{ODDS_API_BASE}/sports/{SPORTS[s]}/odds"
            params = {"apiKey": ODDS_API_KEY, "regions": ODDS_REGIONS, "markets": "h2h,spreads", "oddsFormat": "decimal"}
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code != 200:
                continue
            data = resp.json()
            for game in data:
                analysis = _analyze_game(game, s)
                if analysis:
                    picks.append(analysis)
        except Exception:
            continue
    picks.sort(key=lambda x: x["confidence_score"], reverse=True)
    return jsonify({"picks": picks[:10], "generated_at": datetime.now(timezone.utc).isoformat()})

def _analyze_game(game, sport):
    home = game.get("home_team")
    away = game.get("away_team")
    home_odds_list = []
    away_odds_list = []
    for bk in game.get("bookmakers", []):
        for market in bk.get("markets", []):
            if market.get("key") == "h2h":
                for outcome in market.get("outcomes", []):
                    if outcome.get("name") == home:
                        home_odds_list.append(outcome.get("price", 0))
                    elif outcome.get("name") == away:
                        away_odds_list.append(outcome.get("price", 0))
    if not home_odds_list or not away_odds_list:
        return None
    avg_home = sum(home_odds_list) / len(home_odds_list)
    avg_away = sum(away_odds_list) / len(away_odds_list)
    home_prob = (1 / avg_home) * 100 if avg_home > 0 else 0
    away_prob = (1 / avg_away) * 100 if avg_away > 0 else 0
    if home_prob > away_prob:
        pick_team = home
        pick_prob = home_prob
        pick_odds = avg_home
    else:
        pick_team = away
        pick_prob = away_prob
        pick_odds = avg_away
    if pick_prob < 55:
        return None
    if pick_prob >= 75:
        confidence = "alta"
    elif pick_prob >= 65:
        confidence = "media"
    else:
        confidence = "baja"
    return {"sport": sport, "match": f"{home} vs {away}", "home": home, "away": away, "start_time": game.get("commence_time"), "pick": pick_team, "pick_type": "Moneyline", "probability": round(pick_prob, 1), "odds_decimal": round(pick_odds, 2), "confidence": confidence, "confidence_score": round(pick_prob, 1), "home_prob": round(home_prob, 1), "away_prob": round(away_prob, 1)}

@app.route("/api/ticket/generate")
def generate_ticket():
    legs = int(request.args.get("legs", 3))
    min_conf = float(request.args.get("min_confidence", 65))
    all_picks = []
    for sport_key in SPORTS:
        try:
            url = f"{ODDS_API_BASE}/sports/{SPORTS[sport_key]}/odds"
            params = {"apiKey": ODDS_API_KEY, "regions": ODDS_REGIONS, "markets": "h2h", "oddsFormat": "decimal"}
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code != 200:
                continue
            data = resp.json()
            for game in data:
                analysis = _analyze_game(game, sport_key)
                if analysis and analysis["confidence_score"] >= min_conf:
                    all_picks.append(analysis)
        except Exception:
            continue
    all_picks.sort(key=lambda x: x["confidence_score"], reverse=True)
    selected = all_picks[:legs]
    combined_odds = 1.0
    for pick in selected:
        combined_odds *= pick["odds_decimal"]
    return jsonify({"ticket": {"type": "parlay", "legs": len(selected), "picks": selected, "combined_odds": round(combined_odds, 2), "potential_return_per_100": round(combined_odds * 100, 2)}, "generated_at": datetime.now(timezone.utc).isoformat(), "disclaimer": "Esto es solo analisis estadistico. Apuesta responsablemente."})

@app.route("/api/sports")
def get_sports():
    try:
        url = f"{ODDS_API_BASE}/sports"
        params = {"apiKey": ODDS_API_KEY}
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return jsonify(resp.json())
    except requests.exceptions.RequestException as e:
        return jsonify({"error": str(e)}), 500

@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "version": "2.0.0", "name": "BetAnalyzer Pro API"})

@app.route("/")
def index():
    return jsonify({"name": "BetAnalyzer Pro API", "version": "2.0.0", "endpoints": ["/api/health", "/api/sports", "/api/live/all", "/api/odds/<sport>", "/api/odds/all", "/api/football/live", "/api/football/upcoming/<league>", "/api/football/standings/<league>", "/api/analysis/<sport>", "/api/analysis/all", "/api/ticket/generate"]})

if __name__ == "__main__":
    print(f"BetAnalyzer Pro API v2 corriendo en puerto {PORT}")
    app.run(host="0.0.0.0", port=PORT, debug=True)
