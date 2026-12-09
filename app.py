import os
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import requests
import streamlit as st
from google import genai

st.set_page_config(
    page_title="FUTAQORA | Football Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- FUTAQORA visual system ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');
html, body, [class*="css"] { font-family: Inter, sans-serif; }
.stApp { background: #080b0a; color: #f4f7f4; }
[data-testid="stSidebar"] { background: #0d1210; border-right: 1px solid #1e2a22; }
.hero { padding: 24px 0 18px; border-bottom: 1px solid #233027; margin-bottom: 22px; }
.brand { color:#b7ff38; font-size:13px; font-weight:900; letter-spacing:4px; }
.hero h1 { font-size: clamp(34px, 5vw, 58px); line-height:1; margin:12px 0; font-weight:900; }
.hero p { color:#9aa79d; font-size:14px; }
.eyebrow { color:#b7ff38; letter-spacing:2px; font-size:11px; font-weight:800; }
.panel { background:linear-gradient(145deg,#121a15,#0d120f); border:1px solid #26352a; border-radius:16px; padding:17px; margin-bottom:12px; }
.metric { background:#111813; border:1px solid #26352a; border-radius:14px; padding:15px; }
.muted { color:#9aa79d; font-size:12px; }
.team { font-size:17px; font-weight:800; }
.score { color:#b7ff38; font-size:22px; font-weight:900; }
.status { color:#b7ff38; font-size:11px; font-weight:800; letter-spacing:1px; }
div.stButton > button { background:#b7ff38; color:#081008; border:0; border-radius:9px; font-weight:800; min-height:42px; }
div.stButton > button:hover { background:#d0ff7c; color:#081008; border:0; }
a { color:#b7ff38 !important; }
hr { border-color:#243128; }
</style>
""", unsafe_allow_html=True)

# ---------- Secure configuration ----------
def secret_value(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value).strip()
    except Exception:
        pass
    return os.getenv(name, default).strip()

FOOTBALL_KEY = secret_value("API_FOOTBALL_KEY")
GEMINI_KEY = secret_value("GEMINI_API_KEY")
GEMINI_MODEL = secret_value("GEMINI_MODEL", "gemini-3.8-flash")
BASE_URL = "https://v3.football.api-sports.io"

# ---------- API helpers ----------
def football_get(endpoint: str, params: Optional[dict] = None) -> Dict[str, Any]:
    if not FOOTBALL_KEY:
        raise RuntimeError("API-Football key is not configured in Streamlit Secrets.")
    try:
        response = requests.get(
            f"{BASE_URL}/{endpoint.lstrip('/')}",
            headers={"x-apisports-key": FOOTBALL_KEY},
            params=params or {},
            timeout=25,
        )
        if response.status_code == 429:
            raise RuntimeError("API-Football request limit reached. Please wait before refreshing.")
        response.raise_for_status()
        payload = response.json()
        if payload.get("errors"):
            raise RuntimeError(str(payload["errors"]))
        return payload
    except requests.RequestException as exc:
        raise RuntimeError(f"Football data service error: {exc}") from exc

@st.cache_data(ttl=300, show_spinner=False)
def get_fixtures(day: str, live: bool = False) -> List[dict]:
    params = {"live": "all", "timezone": "Africa/Lagos"} if live else {
        "date": day, "timezone": "Africa/Lagos"
    }
    return football_get("fixtures", params).get("response", [])

@st.cache_data(ttl=3600, show_spinner=False)
def get_players(team_id: int, season: int) -> List[dict]:
    return football_get("players", {"team": team_id, "season": season, "page": 1}).get("response", [])

@st.cache_data(ttl=3600, show_spinner=False)
def get_api_prediction(fixture_id: int) -> List[dict]:
    return football_get("predictions", {"fixture": fixture_id}).get("response", [])

def get_gemini_analysis(fixture: dict, prediction_data: dict) -> str:
    if not GEMINI_KEY:
        raise RuntimeError("Gemini key is not configured in Streamlit Secrets.")
    client = genai.Client(api_key=GEMINI_KEY)
    home = fixture["teams"]["home"]["name"]
    away = fixture["teams"]["away"]["name"]
    league = fixture["league"]["name"]
    kickoff = fixture["fixture"]["date"]
    status = fixture["fixture"]["status"]["long"]
    score = fixture.get("goals") or {}
    prompt = f"""
You are FUTAQORA's football analysis assistant.
Analyse this fixture using ONLY the verified data supplied below. Do not invent injuries,
lineups, recent form, odds, statistics or facts that are not present. Clearly say when
information is unavailable. This is informational analysis, not a guarantee or betting advice.
Fixture: {home} vs {away}
Competition: {league}
Kickoff: {kickoff}
Status: {status}
Current/Final score if supplied: {score}
Provider prediction/comparison data: {prediction_data}
Write concise sections: Match context; What the available data suggests; Key uncertainties;
Cautious outlook. If provider data is empty, explain that there is insufficient data for a
confident matchup assessment. Do not claim certainty or promise accuracy.
"""
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )
    answer = getattr(response, "text", None)
    if not answer:
        raise RuntimeError("Gemini returned an empty response. Try again later.")
    return answer

def fixture_label(item: dict) -> str:
    h = item.get("teams", {}).get("home", {}).get("name", "Home")
    a = item.get("teams", {}).get("away", {}).get("name", "Away")
    status = item.get("fixture", {}).get("status", {}).get("short", "")
    elapsed = item.get("fixture", {}).get("status", {}).get("elapsed")
    goals = item.get("goals") or {}
    score = f"{goals.get('home', '-')} - {goals.get('away', '-')}"
    if status in ("NS", "TBD"):
        score = "vs"
    elif elapsed is not None:
        score += f"  ({elapsed}')"
    return f"{h}  {score}  {a}"

# ---------- Header ----------
st.markdown("""
<div class="hero">
  <div class="brand">FUTAQORA</div>
  <h1>SEE THE GAME.<br><span style="color:#b7ff38">READ THE NUMBERS.</span></h1>
  <p>Football intelligence, match data and evidence-led analysis.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### ⚽ FUTAQORA")
    st.caption("Football Intelligence Platform")
    page = st.radio("NAVIGATION", ["Fixtures & Live Scores", "Match Intelligence", "Player Gallery", "About"])
    st.divider()
    st.caption("Data supplied by API-Football. AI explanations powered by Gemini.")
    if st.button("Clear cached data"):
        st.cache_data.clear()
        st.rerun()

# Status of connections
c1, c2 = st.columns(2)
with c1:
    st.markdown(
        f'<div class="metric"><span class="eyebrow">FOOTBALL DATA</span><br><b>{"CONNECTED KEY ADDED" if FOOTBALL_KEY else "KEY NOT CONFIGURED"}</b></div>',
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f'<div class="metric"><span class="eyebrow">GEMINI AI</span><br><b>{"CONNECTED KEY ADDED" if GEMINI_KEY else "KEY NOT CONFIGURED"}</b></div>',
        unsafe_allow_html=True,
    )
st.write("")

if not FOOTBALL_KEY:
    st.warning("Add API_FOOTBALL_KEY in Streamlit app Secrets before using live football data.")
if not GEMINI_KEY:
    st.info("Add GEMINI_API_KEY in Streamlit app Secrets to enable AI match analysis.")

# ---------- Fixtures and scores ----------
if page == "Fixtures & Live Scores":
    st.markdown('<div class="eyebrow">MATCH CENTRE</div>', unsafe_allow_html=True)
    mode = st.radio("Choose matches", ["Today's fixtures", "Choose a date", "Live now"], horizontal=True)
    selected_day = date.today()
    live_mode = mode == "Live now"
    if mode == "Choose a date":
        selected_day = st.date_input("Fixture date", value=date.today())
    elif mode == "Today's fixtures":
        st.caption(f"Showing fixtures for {date.today().strftime('%A, %d %B %Y')} · West Africa Time")
    if FOOTBALL_KEY:
        try:
            with st.spinner("Fetching football fixtures..."):
                fixtures = get_fixtures(selected_day.isoformat(), live=live_mode)
            st.caption(f"{len(fixtures)} fixture(s) returned by the provider.")
            if not fixtures:
                st.info("No fixtures were returned for this selection. Try another date or check again later.")
            for item in fixtures:
                home = item.get("teams", {}).get("home", {})
                away = item.get("teams", {}).get("away", {})
                league = item.get("league", {}).get("name", "Competition")
                status = item.get("fixture", {}).get("status", {}).get("long", "Scheduled")
                col1, col2, col3 = st.columns([1, 4, 1])
                with col1:
                    st.image(league and item.get("league", {}).get("logo") or "https://placehold.co/72x72/111813/b7ff38?text=F", width=48)
                with col2:
                    st.markdown(f"**{league}** · <span class='muted'>{status}</span>", unsafe_allow_html=True)
                    st.markdown(f"<span class='team'>{home.get('name','Home')} &nbsp; <span style='color:#b7ff38'>vs</span> &nbsp; {away.get('name','Away')}</span>", unsafe_allow_html=True)
                    st.caption(item.get("fixture", {}).get("date", "").replace("T", " ")[:16] + " · Africa/Lagos")
                with col3:
                    goals = item.get("goals") or {}
                    st.markdown(f"<div class='score'>{goals.get('home','-')} : {goals.get('away','-')}</div>", unsafe_allow_html=True)
                st.divider()
        except Exception as exc:
            st.error(str(exc))
    else:
        st.info("Configure your API-Football key in Streamlit Secrets to load fixtures.")

# ---------- Match intelligence ----------
elif page == "Match Intelligence":
    st.markdown('<div class="eyebrow">AI-ASSISTED MATCH ANALYSIS</div>', unsafe_allow_html=True)
    chosen_day = st.date_input("Fixture date", value=date.today(), key="analysis_date")
    if FOOTBALL_KEY:
        try:
            matches = get_fixtures(chosen_day.isoformat(), live=False)
            if matches:
                options = {fixture_label(m): m for m in matches}
                selected_label = st.selectbox("Select a match", list(options.keys()))
                selected = options[selected_label]
                home = selected.get("teams", {}).get("home", {})
                away = selected.get("teams", {}).get("away", {})
                left, right = st.columns(2)
                with left:
                    st.image(home.get("logo", ""), width=80)
                    st.markdown(f"**{home.get('name','Home')}**")
                with right:
                    st.image(away.get("logo", ""), width=80)
                    st.markdown(f"**{away.get('name','Away')}**")
                st.caption(f"{selected.get('league',{}).get('name','')} · {selected.get('fixture',{}).get('date','')}")
                if st.button("Generate match analysis", use_container_width=True):
                    if not GEMINI_KEY:
                        st.error("Gemini key is missing from Streamlit Secrets.")
                    else:
                        try:
                            with st.spinner("Collecting provider prediction data and preparing analysis..."):
                                provider_predictions = get_api_prediction(selected["fixture"]["id"])
                                if provider_predictions:
                                    pred = provider_predictions[0]
                                    with st.expander("Provider comparison data", expanded=False):
                                        st.json(pred.get("predictions", {}))
                                        st.json(pred.get("teams", {}))
                                else:
                                    pred = {}
                                analysis = get_gemini_analysis(selected, pred)
                            st.markdown("### FUTAQORA Match Report")
                            st.markdown(analysis)
                            st.caption("AI-generated explanation based on the data returned by the provider. Not a guarantee of the match result.")
                        except Exception as exc:
                            st.error(f"Analysis could not be completed: {exc}")
            else:
                st.info("No fixtures were returned for this date.")
        except Exception as exc:
            st.error(str(exc))
    else:
        st.info("Configure your API-Football key in Streamlit Secrets first.")

# ---------- Player Gallery ----------
elif page == "Player Gallery":
    st.markdown('<div class="eyebrow">PLAYER SPOTLIGHT</div>', unsafe_allow_html=True)
    st.write("Browse real player photographs returned by API-Football for a selected team.")
    team_id = st.number_input("API-Football team ID", min_value=1, step=1, value=33)
    season = st.number_input("Season start year", min_value=2010, max_value=date.today().year, value=date.today().year, step=1)
    if st.button("Load player photographs", use_container_width=True):
        if not FOOTBALL_KEY:
            st.error("Configure your API-Football key in Streamlit Secrets first.")
        else:
            try:
                with st.spinner("Loading squad..."):
                    players = get_players(int(team_id), int(season))
                if not players:
                    st.info("No player records were returned for that team and season. Try a different team ID or season.")
                else:
                    photo_players = [p.get("player", {}) for p in players if p.get("player", {}).get("photo")]
                    if not photo_players:
                        st.info("No player photographs were included in this response.")
                    cols = st.columns(4)
                    for i, player in enumerate(photo_players[:24]):
                        with cols[i % 4]:
                            st.image(player["photo"], use_container_width=True)
                            st.markdown(f"**{player.get('name','Player')}**")
                            st.caption(player.get("nationality") or "Player")
            except Exception as exc:
                st.error(str(exc))
    st.caption("Player photos depend on the provider's available squad records, season coverage and plan limits.")

else:
    st.markdown('<div class="eyebrow">ABOUT FUTAQORA</div>', unsafe_allow_html=True)
    st.markdown("""
    **FUTAQORA** is a football intelligence platform designed to bring match schedules,
    live scores, player information and data-grounded AI explanations into one place.

    **Data:** API-Football / API-SPORTS  
    **AI:** Google Gemini API  
    **Hosting target:** Streamlit Community Cloud

    Predictions and AI analysis are estimates, not guarantees. Data coverage, refresh frequency
    and API quotas depend on the selected provider plan and competition.
    """)
    st.warning("This is an initial connected release. It does not promise complete coverage of every football competition or unlimited live updates.")
