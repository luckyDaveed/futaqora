import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import requests
import streamlit as st

try:
    from google import genai
except Exception:
    genai = None

# ----------------------------- Configuration -----------------------------
st.set_page_config(
    page_title="FUTAQORA | Football Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="collapsed",
)

API_BASE = "https://v3.football.api-sports.io"
LAGOS_TZ = ZoneInfo("Africa/Lagos")

def secret(name: str, default: str = "") -> str:
    try:
        value = st.secrets.get(name, default)
        if value:
            return str(value).strip()
    except Exception:
        pass
    return os.getenv(name, default).strip()

API_KEY = secret("API_FOOTBALL_KEY")
GEMINI_KEY = secret("GEMINI_API_KEY")
GEMINI_MODEL = secret("GEMINI_MODEL", "gemini-2.5-flash")

# ----------------------------- Premium styling -----------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');
:root { --bg:#070a09; --panel:#101613; --panel2:#141d18; --line:#26342c; --green:#b6ff45; --muted:#93a198; --white:#f4f7f3; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:radial-gradient(ellipse at 70% -10%, #1c3424 0%, #0a100d 34%, #070a09 68%); color:var(--white); }
.block-container { max-width:1420px; padding-top:1.4rem; padding-bottom:3rem; }
header[data-testid="stHeader"] { background:transparent; }
[data-testid="stSidebar"] { background:#0b100d; border-right:1px solid var(--line); }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; letter-spacing:-.04em; }
.brand { display:flex; align-items:center; gap:12px; margin-bottom:10px; }
.brand-mark { width:42px;height:42px;border-radius:14px;background:linear-gradient(135deg,#d5ff79,#79c91d);display:flex;align-items:center;justify-content:center;color:#071006;font-size:23px;font-weight:900;box-shadow:0 0 30px #9bff3c30; }
.brand-name { font-family:'Space Grotesk';font-weight:800;font-size:25px;letter-spacing:.12em;color:#f5f8f4; }
.brand-name span { color:var(--green); }
.brand-sub { color:#839087;font-size:10px;letter-spacing:.23em;text-transform:uppercase;margin-top:-3px; }
.topline { border:1px solid var(--line);background:#0d1410cc;border-radius:16px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;margin:14px 0 24px; }
.live-dot { display:inline-block;width:7px;height:7px;border-radius:50%;background:#b6ff45;box-shadow:0 0 12px #b6ff45;margin-right:8px; }
.eyebrow { color:var(--green);font-size:10px;font-weight:800;letter-spacing:.22em;text-transform:uppercase; }
.hero { background:linear-gradient(115deg,#17251b 0%,#101813 48%,#111a15 100%);border:1px solid #304333;border-radius:25px;padding:30px 32px;position:relative;overflow:hidden;margin-bottom:22px; }
.hero:after { content:'⚽';position:absolute;right:5%;top:-55px;font-size:240px;opacity:.045;transform:rotate(-18deg); }
.hero h1 { font-size:clamp(34px,5vw,58px);line-height:1.02;margin:10px 0 12px;max-width:730px; }
.hero p { color:#aab7ad;max-width:640px;font-size:14px;line-height:1.7; }
.hero-pill { display:inline-block;border:1px solid #536b3b;background:#b6ff4512;color:#d6ff9b;border-radius:99px;padding:7px 12px;font-size:10px;letter-spacing:.12em;font-weight:800;text-transform:uppercase; }
.metric { background:linear-gradient(145deg,#141d17,#0e1511);border:1px solid var(--line);border-radius:17px;padding:17px 18px;min-height:105px; }
.metric-label { color:#92a096;font-size:10px;text-transform:uppercase;letter-spacing:.14em;font-weight:700; }
.metric-value { color:#f5f8f3;font-family:'Space Grotesk';font-size:27px;font-weight:700;margin-top:7px; }
.metric-note { color:#718077;font-size:11px;margin-top:2px; }
.section-head { display:flex;justify-content:space-between;align-items:end;margin:27px 0 13px; }
.section-head h2 {font-size:23px;margin:0;}
.section-head span {color:#829087;font-size:11px;}
.match-card {background:linear-gradient(145deg,#151e18,#0e1410);border:1px solid #29372e;border-radius:18px;padding:17px;margin:8px 0;transition:.2s;}
.match-card:hover {border-color:#8bc83d;transform:translateY(-2px);}
.match-meta {display:flex;justify-content:space-between;color:#87958b;font-size:10px;text-transform:uppercase;letter-spacing:.1em;margin-bottom:15px;}
.team-row {display:grid;grid-template-columns:1fr 42px 1fr;align-items:center;gap:10px;}
.team {display:flex;align-items:center;gap:9px;min-width:0;}
.team.right {justify-content:flex-end;text-align:right;}
.team img {width:30px;height:30px;object-fit:contain;}
.team-name {font-weight:700;font-size:13px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.vs {color:#6f7e73;text-align:center;font-size:11px;font-weight:800;}
.match-foot {border-top:1px solid #26332a;margin-top:14px;padding-top:11px;display:flex;justify-content:space-between;color:#8b998f;font-size:10px;}
.panel {background:#101713;border:1px solid var(--line);border-radius:20px;padding:20px;}
.player-strip {display:flex;gap:14px;overflow:hidden;margin:12px 0 18px;}
.player-tile {min-width:145px;max-width:145px;background:#111a14;border:1px solid #29372e;border-radius:16px;overflow:hidden;}
.player-tile img {width:100%;height:145px;object-fit:cover;object-position:top;background:#1b261e;}
.player-tile div {padding:10px;font-size:11px;font-weight:700;}
.player-tile small {display:block;color:#89968d;font-weight:400;margin-top:3px;}
.stButton>button {background:linear-gradient(135deg,#caff6b,#91db32);color:#081006;border:0;border-radius:11px;font-weight:800;padding:.55rem 1.1rem;}
.stButton>button:hover {background:#e0ffac;color:#071006;border:0;}
.stTextInput input,.stSelectbox div[data-baseweb="select"],.stDateInput input {background:#111a14 !important;color:#f5f8f3 !important;border-color:#2b3a30 !important;border-radius:10px !important;}
.stTabs [data-baseweb="tab-list"] {gap:8px;background:#0c120e;border:1px solid #202d24;padding:7px;border-radius:14px;}
.stTabs [data-baseweb="tab"] {color:#a6b2a9;border-radius:9px;padding:9px 16px;}
.stTabs [aria-selected="true"] {background:#1d2a20;color:#d5ff9a !important;}
div[data-testid="stAlert"] {background:#111a14;border:1px solid #334333;border-radius:12px;}
footer {visibility:hidden;}
hr {border-color:#253229;}
.small-muted {color:#829087;font-size:11px;line-height:1.6;}
.prediction-box {background:#17231a;border:1px solid #3c5734;border-radius:16px;padding:16px;margin:10px 0;}
.badge {display:inline-block;border-radius:99px;background:#b6ff4517;color:#cfff8d;border:1px solid #526b38;padding:5px 9px;font-size:10px;font-weight:800;}
</style>
""", unsafe_allow_html=True)

# ----------------------------- API helpers -----------------------------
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

@st.cache_data(ttl=3600, show_spinner=False)
def get_players(team_id: int, season: int):
    return api_get("players", {"team": team_id, "season": season, "page": 1})

def logo(url, width=30):
    if not url:
        return ""
    return f'<img src="{url}" style="width:{width}px;height:{width}px;object-fit:contain;" />'

def fmt_kickoff(item):
    try:
        dt = datetime.fromisoformat(item["fixture"]["date"].replace("Z", "+00:00")).astimezone(LAGOS_TZ)
        return dt.strftime("%H:%M WAT")
    except Exception:
        return "Time TBC"

def match_card(item):
    fixture = item.get("fixture", {})
    teams = item.get("teams", {})
    league = item.get("league", {})
    status = fixture.get("status", {})
    short = status.get("short", "")
    elapsed = status.get("elapsed")
    live = short in {"1H","2H","HT","ET","P","LIVE","BT"}
    home, away = teams.get("home", {}), teams.get("away", {})
    goals = item.get("goals", {})
    score = f'{goals.get("home") if goals.get("home") is not None else 0} : {goals.get("away") if goals.get("away") is not None else 0}'
    center = f'<div class="vs">{score if live or short in {"FT","AET","PEN"} else "VS"}</div>'
    st.markdown(f"""
    <div class="match-card">
      <div class="match-meta"><span>{league.get("name","Competition")} · {league.get("country","")}</span>
      <span>{("● LIVE "+str(elapsed or "")+"'") if live else fmt_kickoff(item)}</span></div>
      <div class="team-row">
        <div class="team">{logo(home.get("logo"))}<span class="team-name">{home.get("name","Home")}</span></div>
        {center}
        <div class="team right"><span class="team-name">{away.get("name","Away")}</span>{logo(away.get("logo"))}</div>
      </div>
      <div class="match-foot"><span>{fixture.get("venue",{}).get("name") or "Venue not listed"}</span><span>{status.get("long","Scheduled")}</span></div>
    </div>
    """, unsafe_allow_html=True)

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

def fixture_label(item):
    return f'{item.get("teams",{}).get("home",{}).get("name","Home")} vs {item.get("teams",{}).get("away",{}).get("name","Away")} · {item.get("league",{}).get("name","League")}'

# ----------------------------- Header -----------------------------
st.markdown("""
<div class="brand">
 <div class="brand-mark">F</div>
 <div><div class="brand-name">FUTA<span>QORA</span></div><div class="brand-sub">Football intelligence platform</div></div>
</div>
<div class="topline"><span><span class="live-dot"></span><b style="font-size:11px;letter-spacing:.12em">MATCH INTELLIGENCE, REDEFINED</b></span><span style="color:#8d9a91;font-size:11px">SEE THE GAME · UNDERSTAND THE NUMBERS · PREDICT SMARTER</span></div>
""", unsafe_allow_html=True)

# ----------------------------- Hero + metrics -----------------------------
today = datetime.now(LAGOS_TZ).date()
st.markdown(f"""
<div class="hero">
 <span class="hero-pill">THE FUTURE OF FOOTBALL ANALYSIS</span>
 <h1>Read the game.<br><span style="color:#b6ff45">Not just the score.</span></h1>
 <p>One focused destination for fixtures, match data and AI-assisted football insight. Explore the numbers, compare the context and make more informed predictions.</p>
 <div style="color:#829087;font-size:11px;margin-top:18px;letter-spacing:.1em">TODAY · {today.strftime("%A, %d %B %Y").upper()} · WEST AFRICA TIME</div>
</div>
""", unsafe_allow_html=True)

# Tabs first; fixtures loaded once and cached
tab_dash, tab_live, tab_intel, tab_players, tab_about = st.tabs(
    ["◈  Overview", "●  Live Centre", "✦  Match Intelligence", "♙  Player Gallery", "About"]
)

with tab_dash:
    st.markdown('<div class="section-head"><h2>Today at a glance</h2><span>Football across available competitions</span></div>', unsafe_allow_html=True)
    fixtures, err = get_fixtures(today.isoformat(), False)
    if err:
        st.warning(err)
        fixtures = []
    else:
        fixtures = fixtures or []
    live_count = sum(1 for x in fixtures if x.get("fixture",{}).get("status",{}).get("short") in {"1H","2H","HT","ET","P","LIVE"})
    c1,c2,c3,c4 = st.columns(4)
    for col, label, value, note in [
        (c1,"TODAY'S FIXTURES",len(fixtures),"From available API coverage"),
        (c2,"LIVE NOW",live_count,"Among today's returned matches"),
        (c3,"COMPETITIONS",len(set(x.get("league",{}).get("id") for x in fixtures)),"Represented today"),
        (c4,"DATA STATUS","CONNECTED" if API_KEY and not err else "NOT CONNECTED","Provider connection"),
    ]:
        with col:
            st.markdown(f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div><div class="metric-note">{note}</div></div>',unsafe_allow_html=True)
    st.markdown('<div class="section-head"><h2>Featured fixtures</h2><span>Today · WAT</span></div>', unsafe_allow_html=True)
    if fixtures:
        # Put live matches first, then earliest kickoff
        fixtures = sorted(fixtures, key=lambda x: (0 if x.get("fixture",{}).get("status",{}).get("short") in {"1H","2H","HT","ET","P","LIVE"} else 1, x.get("fixture",{}).get("date","")))
        for item in fixtures[:8]:
            match_card(item)
        if len(fixtures) > 8:
            st.caption(f"Showing 8 of {len(fixtures)} returned fixtures. Use Live Centre or Match Intelligence for more.")
    else:
        st.info("No fixtures were returned for today. This can happen when the provider's free-plan coverage does not include a competition or date. Try another date in Match Intelligence.")
    st.markdown('<div class="small-muted">Data coverage and refresh frequency depend on your API-Football plan. Use the refresh button after the cache interval if scores or fixtures have changed.</div>',unsafe_allow_html=True)
    if st.button("↻ Refresh fixtures", key="refresh_home"):
        get_fixtures.clear()
        st.rerun()

with tab_live:
    st.markdown('<div class="section-head"><h2>Live Centre</h2><span>Live scores returned by your data provider</span></div>',unsafe_allow_html=True)
    if st.button("↻ Refresh live scores", key="refresh_live"):
        get_fixtures.clear()
        st.rerun()
    live_items, live_err = get_fixtures(today.isoformat(), True)
    if live_err:
        st.warning(live_err)
    elif live_items:
        st.markdown(f'<span class="badge">{len(live_items)} LIVE / IN-PLAY MATCHES RETURNED</span>',unsafe_allow_html=True)
        for item in live_items:
            match_card(item)
    else:
        st.info("There are no live fixtures in the provider response right now. Live availability depends on competition coverage and your API plan.")

with tab_intel:
    st.markdown('<div class="section-head"><h2>Match Intelligence</h2><span>Provider statistics + AI explanation</span></div>',unsafe_allow_html=True)
    chosen_date = st.date_input("Choose match date", value=today, max_value=today + timedelta(days=14), key="intel_date")
    day_items, day_err = get_fixtures(chosen_date.isoformat(), False)
    if day_err:
        st.warning(day_err)
        day_items = []
    if day_items:
        selected = st.selectbox("Choose a fixture", day_items, format_func=fixture_label)
        home = selected.get("teams",{}).get("home",{}).get("name","Home")
        away = selected.get("teams",{}).get("away",{}).get("name","Away")
        fixture_id = selected.get("fixture",{}).get("id")
        lcol,rcol = st.columns([1,1])
        with lcol:
            st.markdown(f'<div class="panel"><div class="eyebrow">SELECTED MATCH</div><h3 style="margin:10px 0">{home} <span style="color:#b6ff45">vs</span> {away}</h3><div class="small-muted">{selected.get("league",{}).get("name","")} · {fmt_kickoff(selected)}</div></div>',unsafe_allow_html=True)
        with rcol:
            st.markdown('<div class="panel"><div class="eyebrow">ANALYSIS ENGINE</div><h3 style="margin:10px 0">Data-led, not guesswork.</h3><div class="small-muted">The provider prediction endpoint supplies the available match indicators. Gemini explains that information and highlights uncertainty.</div></div>',unsafe_allow_html=True)
        if st.button("Generate match analysis", key="generate_analysis", type="primary"):
            with st.spinner("Gathering provider prediction data..."):
                pred, pred_err = get_prediction(int(fixture_id))
            if pred_err:
                st.error(pred_err)
            elif not pred:
                st.warning("The provider did not return prediction data for this fixture.")
            else:
                pred_json = str(pred[0])[:12000]
                if not GEMINI_KEY:
                    st.warning("Add GEMINI_API_KEY in Streamlit Secrets to enable the written AI analysis.")
                    st.json(pred[0])
                else:
                    prompt = f"""You are FUTAQORA's football analysis assistant. Explain this match using ONLY the supplied provider data. Do not invent injuries, lineups, odds, form, statistics, or probabilities. State clearly when a field is missing. This is informational analysis, not a guarantee or betting instruction. Include: (1) match context, (2) provider prediction summary, (3) factors supporting each side, (4) uncertainty and missing data, (5) a concise balanced conclusion. Keep the language clear and professional.
Fixture: {home} vs {away}
Provider data: {pred_json}"""
                    with st.spinner("FUTAQORA AI is analysing the available data..."):
                        analysis, ai_err = gemini_analysis(prompt)
                    if ai_err:
                        st.error(ai_err)
                        st.json(pred[0])
                    else:
                        st.markdown('<div class="prediction-box"><span class="badge">FUTAQORA AI INSIGHT</span></div>',unsafe_allow_html=True)
                        st.markdown(analysis)
                        with st.expander("View underlying provider data"):
                            st.json(pred[0])
    else:
        st.info("No fixtures were returned for this date. Check the API connection or choose another date.")

with tab_players:
    st.markdown('<div class="section-head"><h2>Player Gallery</h2><span>Official player images returned by API-Football</span></div>',unsafe_allow_html=True)
    st.markdown('<div class="small-muted">Enter an API-Football team ID and season to retrieve player profiles. Images appear only when the provider has them available.</div>',unsafe_allow_html=True)
    pcol1,pcol2 = st.columns(2)
    with pcol1:
        team_id = st.number_input("Team ID", min_value=1, step=1, value=33)
    with pcol2:
        season = st.number_input("Season start year", min_value=2010, max_value=today.year, value=min(2025,today.year), step=1)
    if st.button("Load player photographs", key="load_players"):
        with st.spinner("Loading player profiles..."):
            players, player_err = get_players(int(team_id), int(season))
        if player_err:
            st.error(player_err)
        elif players:
            st.session_state["futaqora_players"] = players
        else:
            st.info("No player profiles were returned for this team and season.")
    players = st.session_state.get("futaqora_players", [])
    if players:
        cols = st.columns(4)
        for idx, row in enumerate(players[:24]):
            player = row.get("player", {})
            with cols[idx % 4]:
                photo = player.get("photo") or ""
                st.markdown(f"""
                <div class="player-tile" style="max-width:none;width:100%">
                  <img src="{photo}" style="width:100%;height:190px;object-fit:cover;object-position:top;background:#1b261e">
                  <div>{player.get("name","Player")}<small>{player.get("nationality") or "Profile"} · {player.get("age") or "Age n/a"}</small></div>
                </div>
                """,unsafe_allow_html=True)
        if len(players) > 24:
            st.caption("Showing the first 24 player profiles returned.")

with tab_about:
    st.markdown('<div class="section-head"><h2>Built for a smarter view of football</h2><span>FUTAQORA</span></div>',unsafe_allow_html=True)
    st.markdown("""
    <div class="panel">
      <div class="eyebrow">OUR PROMISE</div>
      <h2 style="margin:10px 0">See the Game. Understand the Numbers. Predict Smarter.</h2>
      <p style="color:#aab7ad;line-height:1.8">FUTAQORA brings football fixtures, live match information and data-led analysis into one clean experience. We aim to make match context easier to understand without pretending that any prediction is certain.</p>
      <hr>
      <div class="eyebrow">DATA & TRANSPARENCY</div>
      <p class="small-muted">Fixtures, scores, team and player profiles, and provider predictions are supplied by API-Football, subject to its plan limits and competition coverage. AI-generated explanations are produced by Gemini from the data returned for the selected fixture. Missing data is not treated as fact.</p>
      <p class="small-muted">Football outcomes are uncertain. FUTAQORA analysis is informational and should not be treated as a guarantee of results.</p>
    </div>
    """,unsafe_allow_html=True)

st.markdown("""
<hr>
<div style="display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;color:#718077;font-size:10px;letter-spacing:.08em">
 <span>© FUTAQORA · FOOTBALL INTELLIGENCE</span><span>BUILT TO READ THE GAME WITH CLARITY</span>
</div>
""",unsafe_allow_html=True)
