"""FUTAQORA — premium football intelligence dashboard.

Data sources:
- API-Football for fixtures, player profiles/photos, and statistical predictions.
- Gemini for explanations of the provider data.

Predictions are informational estimates, not guarantees or bookmaker odds.
"""
from __future__ import annotations

import html
import os
import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests
import streamlit as st

try:
    from google import genai
except Exception:
    genai = None


# ---------------------------------------------------------------------
# Configuration and secrets
# ---------------------------------------------------------------------
st.set_page_config(
    page_title="FUTAQORA | Football Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_BASE = "https://v3.football.api-sports.io"
LAGOS_TZ = ZoneInfo("Africa/Lagos")
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def secret(name: str, default: str = "") -> str:
    """Read a secret from Streamlit Secrets first, then environment variables."""
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value).strip()
    except Exception:
        pass
    return os.getenv(name, default).strip()


API_KEY = secret("API_FOOTBALL_KEY")
GEMINI_KEY = secret("GEMINI_API_KEY")
GEMINI_MODEL = secret("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)


# ---------------------------------------------------------------------
# Premium interface styling
# ---------------------------------------------------------------------
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root {
  --bg:#070a09; --panel:#101613; --panel2:#141d18; --line:#26342c;
  --green:#b6ff45; --muted:#93a198; --white:#f4f7f3;
}
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:radial-gradient(ellipse at 70% -10%,#1c3424 0%,#0a100d 34%,#070a09 68%);color:var(--white);}
.block-container {max-width:1420px;padding-top:1.35rem;padding-bottom:3rem;}
header[data-testid="stHeader"] {background:transparent;}
h1,h2,h3 {font-family:'Space Grotesk',sans-serif !important;letter-spacing:-.035em;}
.brand {display:flex;align-items:center;gap:12px;margin-bottom:10px;}
.brand-mark {width:42px;height:42px;border-radius:14px;background:linear-gradient(135deg,#d5ff79,#79c91d);display:flex;align-items:center;justify-content:center;color:#071006;font-size:23px;font-weight:900;box-shadow:0 0 30px #9bff3c30;}
.brand-name {font-family:'Space Grotesk';font-weight:800;font-size:25px;letter-spacing:.12em;color:#f5f8f4;}
.brand-name span {color:var(--green);}
.brand-sub {color:#839087;font-size:10px;letter-spacing:.23em;text-transform:uppercase;margin-top:-3px;}
.topline {border:1px solid var(--line);background:#0d1410cc;border-radius:16px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;margin:14px 0 24px;gap:12px;flex-wrap:wrap;}
.live-dot {display:inline-block;width:7px;height:7px;border-radius:50%;background:#b6ff45;box-shadow:0 0 12px #b6ff45;margin-right:8px;}
.eyebrow {color:var(--green);font-size:10px;font-weight:800;letter-spacing:.22em;text-transform:uppercase;}
.hero {background:linear-gradient(115deg,#17251b 0%,#101813 48%,#111a15 100%);border:1px solid #304333;border-radius:25px;padding:30px 32px;position:relative;overflow:hidden;margin-bottom:20px;}
.hero:after {content:'⚽';position:absolute;right:5%;top:-55px;font-size:240px;opacity:.045;transform:rotate(-18deg);}
.hero h1 {font-size:clamp(34px,5vw,58px);line-height:1.02;margin:10px 0 12px;max-width:730px;}
.hero p {color:#aab7ad;max-width:640px;font-size:14px;line-height:1.7;}
.hero-pill {display:inline-block;border:1px solid #536b3b;background:#b6ff4512;color:#d6ff9b;border-radius:99px;padding:7px 12px;font-size:10px;letter-spacing:.12em;font-weight:800;text-transform:uppercase;}
.metric {background:linear-gradient(145deg,#141d17,#0e1511);border:1px solid var(--line);border-radius:17px;padding:17px 18px;min-height:105px;}
.metric-label {color:#92a096;font-size:10px;text-transform:uppercase;letter-spacing:.14em;font-weight:700;}
.metric-value {color:#f5f8f3;font-family:'Space Grotesk';font-size:27px;font-weight:700;margin-top:7px;}
.metric-note {color:#718077;font-size:11px;margin-top:2px;}
.section-head {display:flex;justify-content:space-between;align-items:end;margin:25px 0 13px;gap:10px;flex-wrap:wrap;}
.section-head h2 {font-size:23px;margin:0;}
.section-head span {color:#829087;font-size:11px;}
.match-card {background:linear-gradient(145deg,#151e18,#0e1410);border:1px solid #29372e;border-radius:18px;padding:17px;margin:8px 0;transition:.2s;}
.match-card:hover {border-color:#8bc83d;transform:translateY(-2px);}
.match-meta {display:flex;justify-content:space-between;color:#87958b;font-size:10px;text-transform:uppercase;letter-spacing:.1em;margin-bottom:15px;gap:8px;flex-wrap:wrap;}
.team-row {display:grid;grid-template-columns:1fr 42px 1fr;align-items:center;gap:10px;}
.team {display:flex;align-items:center;gap:9px;min-width:0;}
.team.right {justify-content:flex-end;text-align:right;}
.team img {width:30px;height:30px;object-fit:contain;}
.team-name {font-weight:700;font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.vs {color:#6f7e73;text-align:center;font-size:11px;font-weight:800;}
.match-foot {border-top:1px solid #26332a;margin-top:14px;padding-top:11px;display:flex;justify-content:space-between;color:#8b998f;font-size:10px;gap:8px;flex-wrap:wrap;}
.panel {background:#101713;border:1px solid var(--line);border-radius:20px;padding:20px;}
.spotlight {background:linear-gradient(125deg,#17251b,#0d1510);border:1px solid #344832;border-radius:22px;padding:18px;}
.spotlight img {border-radius:16px;object-fit:cover;object-position:top;max-height:275px;}
.player-tile {background:#111a14;border:1px solid #29372e;border-radius:16px;overflow:hidden;margin-bottom:12px;}
.player-tile img {width:100%;height:190px;object-fit:cover;object-position:top;background:#1b261e;}
.player-tile div {padding:10px;font-size:12px;font-weight:700;}
.player-tile small {display:block;color:#89968d;font-weight:400;margin-top:3px;}
.stButton>button {background:linear-gradient(135deg,#caff6b,#91db32);color:#081006;border:0;border-radius:11px;font-weight:800;padding:.55rem 1.1rem;}
.stButton>button:hover {background:#e0ffac;color:#071006;border:0;}
.stTextInput input,.stSelectbox div[data-baseweb="select"],.stDateInput input,.stNumberInput input {background:#111a14 !important;color:#f5f8f3 !important;border-color:#2b3a30 !important;border-radius:10px !important;}
.stTabs [data-baseweb="tab-list"] {gap:8px;background:#0c120e;border:1px solid #202d24;padding:7px;border-radius:14px;overflow-x:auto;}
.stTabs [data-baseweb="tab"] {color:#a6b2a9;border-radius:9px;padding:9px 16px;}
.stTabs [aria-selected="true"] {background:#1d2a20;color:#d5ff9a !important;}
div[data-testid="stAlert"] {background:#111a14;border:1px solid #334333;border-radius:12px;}
footer {visibility:hidden;}
hr {border-color:#253229;}
.small-muted {color:#829087;font-size:11px;line-height:1.6;}
.badge {display:inline-block;border-radius:99px;background:#b6ff4517;color:#cfff8d;border:1px solid #526b38;padding:5px 9px;font-size:10px;font-weight:800;}
.market-card {background:linear-gradient(145deg,#17231a,#101713);border:1px solid #354a34;border-radius:15px;padding:15px;min-height:112px;margin:7px 0;}
.market-label {color:#93a198;font-size:10px;letter-spacing:.12em;text-transform:uppercase;font-weight:800;}
.market-value {color:#e9f5e6;font-family:'Space Grotesk';font-size:22px;font-weight:700;margin-top:7px;}
.market-note {color:#91a094;font-size:11px;margin-top:4px;line-height:1.45;}
@media(max-width:760px) {
  .hero {padding:23px 19px;}
  .hero h1 {font-size:36px;}
  .brand-name {font-size:22px;}
  .block-container {padding-left:1rem;padding-right:1rem;}
}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------
# API helpers and cached data
# ---------------------------------------------------------------------
def api_get(endpoint: str, params: dict | None = None):
    if not API_KEY:
        return None, "API-Football key has not been added to Streamlit Secrets."
    try:
        response = requests.get(
            f"{API_BASE}/{endpoint.lstrip('/')}",
            headers={"x-apisports-key": API_KEY},
            params=params or {},
            timeout=22,
        )
        response.raise_for_status()
        payload = response.json()
        errors = payload.get("errors")
        if errors:
            return None, f"API-Football response: {errors}"
        return payload.get("response", []), None
    except requests.RequestException as exc:
        return None, f"Could not reach API-Football: {exc}"
    except Exception as exc:
        return None, f"Unexpected API response: {exc}"


@st.cache_data(ttl=300, show_spinner=False)
def get_fixtures(day: str, live: bool = False):
    params = {"live": "all"} if live else {"date": day, "timezone": "Africa/Lagos"}
    return api_get("fixtures", params)


@st.cache_data(ttl=3600, show_spinner=False)
def get_prediction(fixture_id: int):
    return api_get("predictions", {"fixture": fixture_id})


@st.cache_data(ttl=86400, show_spinner=False)
def get_league_players(league_id: int, season: int):
    """Fetch one cached page of actual player profiles and photo URLs."""
    return api_get("players", {"league": league_id, "season": season, "page": 1})


def get_player_pool(league_id: int, season: int):
    """Fetch a cached player page; fall back one season if profiles/photos are absent."""
    def profiles_with_photos(rows):
        return [
            row for row in (rows or [])
            if (row.get("player") or {}).get("photo")
        ]

    players, err = get_league_players(league_id, season)
    usable = profiles_with_photos(players)
    used_season = season
    if not err and not usable:
        players, err = get_league_players(league_id, season - 1)
        usable = profiles_with_photos(players)
        used_season = season - 1
    if err:
        return [], err, used_season
    return usable, None, used_season


def safe_text(value, fallback=""):
    return html.escape(str(value if value not in (None, "") else fallback))


def logo(url, width=30):
    if not url:
        return ""
    safe_url = html.escape(str(url), quote=True)
    return f'<img src="{safe_url}" style="width:{width}px;height:{width}px;object-fit:contain;" />'


def fmt_kickoff(item):
    try:
        dt = datetime.fromisoformat(
            item["fixture"]["date"].replace("Z", "+00:00")
        ).astimezone(LAGOS_TZ)
        return dt.strftime("%H:%M WAT")
    except Exception:
        return "Time TBC"


def fixture_label(item):
    home = item.get("teams", {}).get("home", {}).get("name", "Home")
    away = item.get("teams", {}).get("away", {}).get("name", "Away")
    league = item.get("league", {}).get("name", "League")
    return f"{home} vs {away} · {league}"


def match_card(item):
    fixture = item.get("fixture", {})
    teams = item.get("teams", {})
    league = item.get("league", {})
    status = fixture.get("status", {})
    short = status.get("short", "")
    elapsed = status.get("elapsed")
    live = short in {"1H", "2H", "HT", "ET", "P", "LIVE", "BT"}
    home, away = teams.get("home", {}), teams.get("away", {})
    goals = item.get("goals", {})
    if live or short in {"FT", "AET", "PEN"}:
        score = f'{goals.get("home") if goals.get("home") is not None else 0} : {goals.get("away") if goals.get("away") is not None else 0}'
        center = f'<div class="vs">{score}</div>'
    else:
        center = '<div class="vs">VS</div>'
    league_name = safe_text(league.get("name"), "Competition")
    country = safe_text(league.get("country"), "")
    home_name = safe_text(home.get("name"), "Home")
    away_name = safe_text(away.get("name"), "Away")
    live_text = f"● LIVE {elapsed or ''}'" if live else fmt_kickoff(item)
    venue = safe_text(fixture.get("venue", {}).get("name"), "Venue not listed")
    state = safe_text(status.get("long"), "Scheduled")
    st.markdown(
        f"""
        <div class="match-card">
          <div class="match-meta"><span>{league_name} · {country}</span><span>{live_text}</span></div>
          <div class="team-row">
            <div class="team">{logo(home.get("logo"))}<span class="team-name">{home_name}</span></div>
            {center}
            <div class="team right"><span class="team-name">{away_name}</span>{logo(away.get("logo"))}</div>
          </div>
          <div class="match-foot"><span>{venue}</span><span>{state}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------
# Automatic real-player photo spotlight
# ---------------------------------------------------------------------
PLAYER_LEAGUES = {
    "Premier League": 39,
    "La Liga": 140,
    "Serie A": 135,
    "Bundesliga": 78,
    "Ligue 1": 61,
}


def render_player_spotlight(players, used_season: int):
    """Cycle through real API-Football player photos while the page is open."""
    st.markdown(
        '<div class="section-head"><h2>Player Spotlight</h2>'
        '<span>Real player profiles · automatic rotation</span></div>',
        unsafe_allow_html=True,
    )
    if not players:
        st.info(
            "Player photographs are not available from the selected competition "
            "on the current API-Football coverage. The carousel will appear when "
            "the provider returns player profiles with photos."
        )
        return

    @st.fragment(run_every=12)
    def rotating_player():
        index = int(time.time() // 12) % len(players)
        row = players[index]
        player = row.get("player", {})
        stats = row.get("statistics") or []
        team_name = "Club information unavailable"
        if stats:
            team_name = stats[0].get("team", {}).get("name") or team_name
        pcol, tcol = st.columns([1, 2], vertical_alignment="center")
        with pcol:
            st.image(player.get("photo"), use_container_width=True)
        with tcol:
            st.markdown('<span class="badge">AUTO-ROTATING PLAYER FEATURE</span>', unsafe_allow_html=True)
            st.markdown(f"### {safe_text(player.get('name'), 'Featured player')}")
            st.markdown(f"**{safe_text(team_name)}**")
            nationality = player.get("nationality") or "Nationality not listed"
            age = player.get("age")
            detail = f"{nationality} · {age} years" if age else nationality
            st.caption(detail)
            st.markdown(
                f'<div class="small-muted">Competition player database · {used_season} season. '
                'The photograph changes automatically every 12 seconds while this page is open.</div>',
                unsafe_allow_html=True,
            )

    rotating_player()


# ---------------------------------------------------------------------
# Predictions / betting-market labels from provider data
# ---------------------------------------------------------------------
def parse_percent(value):
    if value is None:
        return None
    try:
        number = float(str(value).replace("%", "").strip())
        return max(0.0, min(100.0, number))
    except (TypeError, ValueError):
        return None


def parse_under_over(value):
    """Normalise API-Football under_over values such as 'Over 2.5', '+2.5', '-2.5'."""
    if value in (None, ""):
        return None
    text = str(value).strip()
    lower = text.lower()
    match = re.search(r"(\d+(?:\.\d+)?)", text)
    line = match.group(1) if match else ""
    if "over" in lower or text.startswith("+"):
        return f"OVER {line}" if line else text.upper()
    if "under" in lower or text.startswith("-"):
        return f"UNDER {line}" if line else text.upper()
    return text.upper()


def render_market_card(column, label, value, note="Provider prediction"):
    with column:
        st.markdown(
            f"""
            <div class="market-card">
              <div class="market-label">{safe_text(label)}</div>
              <div class="market-value">{safe_text(value, 'Not supplied')}</div>
              <div class="market-note">{safe_text(note)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_prediction_markets(payload, selected):
    """Display only markets or probability values actually present in provider data."""
    predictions = payload.get("predictions") or {}
    teams = payload.get("teams") or selected.get("teams") or {}
    home_team = teams.get("home") or {}
    away_team = teams.get("away") or {}
    home_name = home_team.get("name") or "Home"
    away_name = away_team.get("name") or "Away"
    percent = predictions.get("percent") or {}

    st.markdown(
        '<div class="section-head"><h2>Match prediction markets</h2>'
        '<span>API-Football statistical forecast</span></div>',
        unsafe_allow_html=True,
    )

    home_pct = parse_percent(percent.get("home"))
    draw_pct = parse_percent(percent.get("draw"))
    away_pct = parse_percent(percent.get("away"))
    c1, c2, c3 = st.columns(3)
    render_prediction_value = lambda n: f"{n:.0f}%" if n is not None else "Not supplied"
    render_market_card(c1, "1 · Home win", render_prediction_value(home_pct), home_name)
    render_market_card(c2, "X · Draw", render_prediction_value(draw_pct), "Draw probability")
    render_market_card(c3, "2 · Away win", render_prediction_value(away_pct), away_name)

    # Double chance is derived only from provider 1X2 percentages / win-or-draw flag.
    winner = predictions.get("winner") or {}
    winner_id = winner.get("id")
    home_id, away_id = home_team.get("id"), away_team.get("id")
    win_or_draw = predictions.get("win_or_draw")
    if home_pct is not None and draw_pct is not None and away_pct is not None:
        dc_col1, dc_col2, dc_col3 = st.columns(3)
        render_market_card(dc_col1, "Double chance · 1X", f"{home_pct + draw_pct:.0f}%",
                           f"{home_name} win or draw · combined from provider 1X2")
        render_market_card(dc_col2, "Double chance · X2", f"{draw_pct + away_pct:.0f}%",
                           f"{away_name} win or draw · combined from provider 1X2")
        render_market_card(dc_col3, "Double chance · 12", f"{home_pct + away_pct:.0f}%",
                           "Either team wins · combined from provider 1X2")
    elif win_or_draw is True and winner_id == home_id:
        render_market_card(st.columns(1)[0], "Double chance", "1X", f"{home_name} win or draw · provider flag")
    elif win_or_draw is True and winner_id == away_id:
        render_market_card(st.columns(1)[0], "Double chance", "X2", f"{away_name} win or draw · provider flag")
    else:
        render_market_card(st.columns(1)[0], "Double chance", "Not supplied",
                           "No provider 1X2 percentages or win-or-draw indicator returned")

    under_over = parse_under_over(predictions.get("under_over"))
    goals = predictions.get("goals") or {}
    h_goals = goals.get("home")
    a_goals = goals.get("away")
    c1, c2, c3 = st.columns(3)
    render_market_card(c1, "Total goals · Over/Under", under_over or "Not supplied",
                       "Provider's under/over forecast" if under_over else "No under/over selection returned")
    render_market_card(c2, "Home team goals", h_goals or "Not supplied", home_name)
    render_market_card(c3, "Away team goals", a_goals or "Not supplied", away_name)

    # The API-Football predictions endpoint does not directly provide a BTTS pick.
    # Never manufacture one from unrelated fields.
    btts = predictions.get("both_teams_to_score") or predictions.get("btts")
    render_market_card(
        st.columns(1)[0],
        "Both teams to score",
        btts if btts not in (None, "") else "Not supplied",
        "Shown only when the provider supplies a direct BTTS field",
    )

    advice = predictions.get("advice")
    winner_name = winner.get("name")
    winner_comment = winner.get("comment")
    if advice or winner_name or winner_comment:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown('<span class="badge">PROVIDER ADVICE</span>', unsafe_allow_html=True)
        if winner_name:
            st.markdown(f"**Potential winner:** {safe_text(winner_name)}")
        if winner_comment:
            st.write(winner_comment)
        if advice:
            st.write(advice)
        st.markdown("</div>", unsafe_allow_html=True)

    st.caption(
        "Probabilities and market selections are displayed only when returned by "
        "API-Football. Double Chance may be calculated from its 1X2 percentages. "
        "Missing markets are labelled rather than guessed."
    )


# ---------------------------------------------------------------------
# Gemini match explanation
# ---------------------------------------------------------------------
def gemini_analysis(prompt: str):
    if not GEMINI_KEY:
        return None, "Gemini key has not been added to Streamlit Secrets."
    if genai is None:
        return None, "Gemini library is not installed. Check requirements.txt."
    try:
        client = genai.Client(api_key=GEMINI_KEY)
        result = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        return getattr(result, "text", None) or "The AI returned an empty response.", None
    except Exception as exc:
        return None, f"Gemini could not complete the analysis: {exc}"


# ---------------------------------------------------------------------
# Header and hero
# ---------------------------------------------------------------------
today = datetime.now(LAGOS_TZ).date()

st.markdown(
    """
<div class="brand">
  <div class="brand-mark">F</div>
  <div><div class="brand-name">FUTA<span>QORA</span></div>
  <div class="brand-sub">Football intelligence platform</div></div>
</div>
<div class="topline">
  <span><span class="live-dot"></span><b style="font-size:11px;letter-spacing:.12em">MATCH INTELLIGENCE, REDEFINED</b></span>
  <span style="color:#8d9a91;font-size:11px">SEE THE GAME · UNDERSTAND THE NUMBERS · PREDICT SMARTER</span>
</div>
""",
    unsafe_allow_html=True,
)

st.markdown(
    f"""
<div class="hero">
  <span class="hero-pill">THE FUTURE OF FOOTBALL ANALYSIS</span>
  <h1>Read the game.<br><span style="color:#b6ff45">Not just the score.</span></h1>
  <p>One focused destination for fixtures, live match data, player profiles and AI-assisted football insight.
     Compare the context and explore data-led match predictions.</p>
  <div style="color:#829087;font-size:11px;margin-top:18px;letter-spacing:.1em">
    TODAY · {today.strftime("%A, %d %B %Y").upper()} · WEST AFRICA TIME
  </div>
</div>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------
# Main navigation
# ---------------------------------------------------------------------
tab_dash, tab_live, tab_intel, tab_players, tab_about = st.tabs(
    ["◈  Overview", "●  Live Centre", "✦  Match Intelligence", "♙  Player Gallery", "About"]
)


# ---------------------------------------------------------------------
# Overview
# ---------------------------------------------------------------------
with tab_dash:
    # The spotlight is fed automatically from real API-Football profile data.
    overview_players, player_error, spotlight_season = get_player_pool(39, today.year)
    render_player_spotlight(overview_players, spotlight_season)

    st.markdown(
        '<div class="section-head"><h2>Today at a glance</h2>'
        '<span>Football across available competitions</span></div>',
        unsafe_allow_html=True,
    )
    fixtures, fixture_error = get_fixtures(today.isoformat(), False)
    fixtures = fixtures or []
    if fixture_error:
        st.warning(fixture_error)

    live_count = sum(
        1 for item in fixtures
        if item.get("fixture", {}).get("status", {}).get("short")
        in {"1H", "2H", "HT", "ET", "P", "LIVE"}
    )
    competition_count = len(
        {item.get("league", {}).get("id") for item in fixtures if item.get("league", {}).get("id")}
    )
    c1, c2, c3, c4 = st.columns(4)
    metric_items = [
        (c1, "TODAY'S FIXTURES", len(fixtures), "From available API coverage"),
        (c2, "LIVE NOW", live_count, "Among today's returned matches"),
        (c3, "COMPETITIONS", competition_count, "Represented today"),
        (c4, "DATA STATUS", "CONNECTED" if API_KEY and not fixture_error else "NOT CONNECTED",
         "Provider connection"),
    ]
    for col, label, value, note in metric_items:
        with col:
            st.markdown(
                f'<div class="metric"><div class="metric-label">{label}</div>'
                f'<div class="metric-value">{value}</div>'
                f'<div class="metric-note">{note}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown(
        '<div class="section-head"><h2>Featured fixtures</h2><span>Today · WAT</span></div>',
        unsafe_allow_html=True,
    )
    if fixtures:
        fixtures = sorted(
            fixtures,
            key=lambda item: (
                0 if item.get("fixture", {}).get("status", {}).get("short")
                in {"1H", "2H", "HT", "ET", "P", "LIVE"} else 1,
                item.get("fixture", {}).get("date", ""),
            ),
        )
        for item in fixtures[:8]:
            match_card(item)
        if len(fixtures) > 8:
            st.caption(
                f"Showing 8 of {len(fixtures)} returned fixtures. "
                "Use Live Centre or Match Intelligence for more."
            )
    else:
        st.info(
            "No fixtures were returned for today. This can happen when the provider's "
            "plan does not include a competition or date. Try another date in Match Intelligence."
        )

    if player_error:
        st.caption(f"Player photo feed: {player_error}")
    st.markdown(
        '<div class="small-muted">Fixture and player coverage depends on your API-Football plan. '
        'Player photographs rotate automatically while the Overview page is open.</div>',
        unsafe_allow_html=True,
    )
    if st.button("↻ Refresh overview data", key="refresh_home"):
        get_fixtures.clear()
        get_league_players.clear()
        st.rerun()


# ---------------------------------------------------------------------
# Live Centre
# ---------------------------------------------------------------------
with tab_live:
    st.markdown(
        '<div class="section-head"><h2>Live Centre</h2>'
        '<span>Live scores returned by your data provider</span></div>',
        unsafe_allow_html=True,
    )
    if st.button("↻ Refresh live scores", key="refresh_live"):
        get_fixtures.clear()
        st.rerun()
    live_items, live_error = get_fixtures(today.isoformat(), True)
    if live_error:
        st.warning(live_error)
    elif live_items:
        st.markdown(
            f'<span class="badge">{len(live_items)} LIVE / IN-PLAY MATCHES RETURNED</span>',
            unsafe_allow_html=True,
        )
        for item in live_items:
            match_card(item)
    else:
        st.info(
            "There are no live fixtures in the provider response right now. "
            "Live availability depends on competition coverage and your API plan."
        )


# ---------------------------------------------------------------------
# Match Intelligence and predictions
# ---------------------------------------------------------------------
with tab_intel:
    st.markdown(
        '<div class="section-head"><h2>Match Intelligence</h2>'
        '<span>Statistical markets + AI explanation</span></div>',
        unsafe_allow_html=True,
    )
    chosen_date = st.date_input(
        "Choose match date",
        value=today,
        min_value=today - timedelta(days=30),
        max_value=today + timedelta(days=14),
        key="intel_date",
    )
    day_items, day_error = get_fixtures(chosen_date.isoformat(), False)
    if day_error:
        st.warning(day_error)
        day_items = []
    if day_items:
        selected = st.selectbox(
            "Choose a fixture",
            day_items,
            format_func=fixture_label,
            key="intel_fixture",
        )
        selected_teams = selected.get("teams", {})
        home = selected_teams.get("home", {}).get("name", "Home")
        away = selected_teams.get("away", {}).get("name", "Away")
        fixture_id = selected.get("fixture", {}).get("id")
        left, right = st.columns(2)
        with left:
            st.markdown(
                f'<div class="panel"><div class="eyebrow">SELECTED MATCH</div>'
                f'<h3 style="margin:10px 0">{safe_text(home)} '
                f'<span style="color:#b6ff45">vs</span> {safe_text(away)}</h3>'
                f'<div class="small-muted">{safe_text(selected.get("league", {}).get("name"), "")} · '
                f'{fmt_kickoff(selected)}</div></div>',
                unsafe_allow_html=True,
            )
        with right:
            st.markdown(
                '<div class="panel"><div class="eyebrow">PREDICTION ENGINE</div>'
                '<h3 style="margin:10px 0">Read the probabilities.</h3>'
                '<div class="small-muted">The provider supplies statistical 1X2 and goals forecasts. '
                'FUTAQORA presents available markets and uses Gemini to explain the data.</div></div>',
                unsafe_allow_html=True,
            )

        if st.button("Load match predictions", key="load_match_predictions", type="primary"):
            with st.spinner("Retrieving match prediction data..."):
                prediction_rows, prediction_error = get_prediction(int(fixture_id))
            if prediction_error:
                st.error(prediction_error)
            elif not prediction_rows:
                st.warning("The provider did not return prediction data for this fixture.")
            else:
                st.session_state["futaqora_prediction"] = prediction_rows[0]
                st.session_state["futaqora_prediction_fixture"] = int(fixture_id)

        current_prediction = st.session_state.get("futaqora_prediction")
        current_fixture = st.session_state.get("futaqora_prediction_fixture")
        if current_prediction and current_fixture == int(fixture_id):
            render_prediction_markets(current_prediction, selected)

            st.markdown(
                '<div class="section-head"><h2>FUTAQORA AI match insight</h2>'
                '<span>Explanation of the available provider data</span></div>',
                unsafe_allow_html=True,
            )
            if st.button("Generate AI match explanation", key="generate_analysis"):
                prompt = f"""You are FUTAQORA's football analysis assistant.
Use ONLY the supplied API-Football data. Do not invent odds, injuries, lineups,
statistics, probabilities, team form or events. Explain the available 1X2
percentages, draw probability, under/over forecast, double-chance indicator,
goal estimates and provider advice when present. Explicitly identify markets
that are missing, including BTTS when not supplied. Explain uncertainty and
state that a prediction is not a guarantee or betting instruction.
Use clear, concise professional language with headings.

Fixture: {home} vs {away}
Competition: {selected.get('league', {}).get('name', 'Not listed')}
Provider prediction data: {str(current_prediction)[:14000]}
"""
                with st.spinner("FUTAQORA AI is analysing the available data..."):
                    explanation, ai_error = gemini_analysis(prompt)
                if ai_error:
                    st.error(ai_error)
                else:
                    st.markdown('<div class="panel"><span class="badge">FUTAQORA AI INSIGHT</span></div>',
                                unsafe_allow_html=True)
                    st.markdown(explanation)

            with st.expander("View underlying provider data"):
                st.json(current_prediction)
    elif not day_error:
        st.info(
            "No fixtures were returned for this date. Check provider coverage "
            "or choose another date."
        )


# ---------------------------------------------------------------------
# Player Gallery
# ---------------------------------------------------------------------
with tab_players:
    st.markdown(
        '<div class="section-head"><h2>Player Gallery</h2>'
        '<span>Official profile photographs returned by API-Football</span></div>',
        unsafe_allow_html=True,
    )
    league_name = st.selectbox("Competition", list(PLAYER_LEAGUES.keys()), key="gallery_league")
    league_id = PLAYER_LEAGUES[league_name]
    season = st.number_input(
        "Season start year",
        min_value=2010,
        max_value=today.year,
        value=today.year,
        step=1,
        key="gallery_season",
    )
    if st.button("Load player gallery", key="load_gallery"):
        with st.spinner("Loading player profiles and photographs..."):
            gallery_players, gallery_error, actual_season = get_player_pool(league_id, int(season))
        st.session_state["futaqora_gallery_players"] = gallery_players
        st.session_state["futaqora_gallery_error"] = gallery_error
        st.session_state["futaqora_gallery_season"] = actual_season

    gallery_players = st.session_state.get("futaqora_gallery_players", [])
    gallery_error = st.session_state.get("futaqora_gallery_error")
    if gallery_error:
        st.warning(gallery_error)
    elif gallery_players:
        actual_season = st.session_state.get("futaqora_gallery_season", int(season))
        st.caption(
            f"{league_name} · {actual_season} season · "
            f"{len(gallery_players)} player profiles with available photographs"
        )
        columns = st.columns(4)
        for index, row in enumerate(gallery_players[:24]):
            player = row.get("player", {})
            stats = row.get("statistics") or []
            club = stats[0].get("team", {}).get("name", "Club not listed") if stats else "Club not listed"
            with columns[index % 4]:
                st.image(player.get("photo"), use_container_width=True)
                st.markdown(
                    f"**{safe_text(player.get('name'), 'Player')}**  \n"
                    f"<span class='small-muted'>{safe_text(club)}</span>",
                    unsafe_allow_html=True,
                )
        if len(gallery_players) > 24:
            st.caption("Showing the first 24 profiles returned by the provider.")
    else:
        st.info(
            "Choose a competition and tap Load player gallery. The automatic "
            "Player Spotlight on the Overview page works independently."
        )


# ---------------------------------------------------------------------
# About
# ---------------------------------------------------------------------
with tab_about:
    st.markdown(
        '<div class="section-head"><h2>Built for a smarter view of football</h2>'
        '<span>FUTAQORA</span></div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        """
<div class="panel">
  <div class="eyebrow">OUR PROMISE</div>
  <h2 style="margin:10px 0">See the Game. Understand the Numbers. Predict Smarter.</h2>
  <p style="color:#aab7ad;line-height:1.8">
    FUTAQORA brings football fixtures, live match information, player profiles and
    data-led market forecasts into one clean experience. It is designed to make
    match context easier to understand without pretending that any prediction is certain.
  </p>
  <hr>
  <div class="eyebrow">DATA & TRANSPARENCY</div>
  <p class="small-muted">
    Fixtures, scores, team and player profiles, photographs and statistical predictions
    are supplied by API-Football, subject to subscription limits and competition coverage.
    Gemini generates written explanations from the returned provider data.
  </p>
  <p class="small-muted">
    The API-Football prediction feed provides 1X2 percentages and an under/over forecast
    when available. Double Chance can be derived from those percentages. BTTS is shown
    only when a direct provider field exists; FUTAQORA does not invent missing markets.
  </p>
  <p class="small-muted">
    Predictions are informational estimates, not guarantees, and are not bookmaker odds.
    Actual market availability depends on the provider response for each fixture.
  </p>
</div>
""",
        unsafe_allow_html=True,
    )

st.markdown(
    """
<hr>
<div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;color:#718077;font-size:10px;letter-spacing:.08em">
  <span>© FUTAQORA · FOOTBALL INTELLIGENCE</span>
  <span>BUILT TO READ THE GAME WITH CLARITY</span>
</div>
""",
    unsafe_allow_html=True,
)
