import os
import re
import json
import time
import boto3
import pandas as pd
import streamlit as st

AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")
ATHENA_DATABASE = os.environ.get("ATHENA_DATABASE", "cricket_processed_db")
ATHENA_OUTPUT_LOCATION = os.environ.get(
    "ATHENA_OUTPUT_LOCATION",
    "s3://cricket-pipeline-raw-df8e6c82/athena-results/",
)

st.set_page_config(page_title="Cricket Pipeline Dashboard", page_icon="🏏", layout="wide")

athena_client = boto3.client("athena", region_name=AWS_REGION)

# ---------------------------------------------------------------------------
# DESIGN SYSTEM
# Palette: floodlit-stadium-at-night. Turf green = live/in-play. Amber = the
# glow of stadium floodlights, used as the single accent for numbers/links.
# Type: Oswald (condensed, stadium signage) for headlines, JetBrains Mono
# (tabular digits) for every score/number so figures always align.
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Oswald:wght@500;600;700;800&family=JetBrains+Mono:wght@500;600;700&display=swap');

    :root {
        --bg: #0A0E27;
        --bg-glow-1: #1B1464;
        --bg-glow-2: #0D2E4E;
        --panel: #171B3D;
        --panel-2: #1F2452;
        --line: #3B4080;
        --green: #00E676;
        --green-dim: #0F5C3E;
        --orange: #FF8A3D;
        --cyan: #3DDBFF;
        --violet: #9D7BFF;
        --pink: #FF4D8D;
        --gray: #8489B8;
        --text: #FFFFFF;
        --text-dim: #B4B8E8;
        --text-mute: #8489B8;
    }

    .stApp {
        background:
            radial-gradient(ellipse 900px 500px at 10% -10%, rgba(27,20,100,0.55), transparent),
            radial-gradient(ellipse 900px 500px at 100% 0%, rgba(13,46,78,0.55), transparent),
            var(--bg);
    }
    [data-testid="stHeader"] { background: transparent; }

    /* Energy bar — the one signature flourish, used once at the top */
    .floodlight-bar {
        height: 4px;
        width: 100%;
        margin-bottom: 30px;
        border-radius: 3px;
        background: linear-gradient(90deg, var(--green), var(--cyan), var(--violet), var(--pink), var(--orange));
        box-shadow: 0 0 16px rgba(61,219,255,0.35);
    }

    .hero-row {
        display: flex;
        align-items: baseline;
        gap: 14px;
        margin-bottom: 6px;
    }
    .hero-title {
        font-family: 'Oswald', sans-serif;
        font-weight: 800;
        font-size: 36px;
        letter-spacing: 0.5px;
        color: var(--text);
        text-transform: uppercase;
    }
    .hero-mark { font-size: 32px; }

    .stat-row {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        margin: 4px 0 26px 0;
    }
    .stat-chip {
        background: var(--panel-2);
        border: 1px solid var(--line);
        border-radius: 12px;
        padding: 14px 20px;
        min-width: 100px;
        border-top: 3px solid var(--orange);
    }
    .stat-chip--total { border-top-color: var(--cyan); }
    .stat-chip--live { border-top-color: var(--green); }
    .stat-chip--upcoming { border-top-color: var(--violet); }
    .stat-chip--finished { border-top-color: var(--gray); }
    .stat-chip .stat-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 26px;
        font-weight: 700;
        color: var(--text);
        font-variant-numeric: tabular-nums;
        line-height: 1.1;
    }
    .stat-chip .stat-label {
        font-family: 'Oswald', sans-serif;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        color: var(--text-mute);
        margin-top: 4px;
    }

    .section-label {
        font-family: 'Oswald', sans-serif;
        font-weight: 700;
        font-size: 15px;
        letter-spacing: 1.8px;
        text-transform: uppercase;
        color: var(--cyan);
        margin: 6px 0 18px 0;
    }

    /* Tabs — vibrant pill-style */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 2px solid var(--line);
        margin-bottom: 6px;
    }
    .stTabs [data-baseweb="tab"] {
        font-family: 'Oswald', sans-serif;
        font-weight: 700;
        font-size: 14px;
        letter-spacing: 1px;
        text-transform: uppercase;
        color: var(--text-dim);
        padding: 10px 6px;
    }
    .stTabs [aria-selected="true"] {
        color: var(--green) !important;
    }
    .stTabs [data-baseweb="tab-highlight"] {
        background-color: var(--green) !important;
        height: 3px !important;
        box-shadow: 0 0 10px rgba(0,230,118,0.6);
    }

    /* Match card */
    .match-card {
        background: linear-gradient(150deg, var(--panel) 0%, var(--panel-2) 100%);
        border: 1px solid var(--line);
        border-left: 5px solid var(--gray);
        border-radius: 14px;
        padding: 22px 26px;
        margin-bottom: 18px;
        box-shadow: 0 6px 20px rgba(0,0,0,0.35);
    }
    .match-card.is-live {
        border-left-color: var(--green);
        box-shadow: 0 6px 24px rgba(0,230,118,0.12);
    }
    .match-card.is-finished { border-left-color: var(--gray); }

    .match-title {
        color: var(--text);
        font-size: 13px;
        font-weight: 700;
        letter-spacing: 0.5px;
        text-transform: uppercase;
        margin-bottom: 14px;
        line-height: 1.5;
        opacity: 0.92;
    }

    .status-row { display: flex; align-items: center; gap: 9px; margin-bottom: 12px; }
    .live-dot {
        width: 10px; height: 10px; border-radius: 50%;
        background: var(--green);
        box-shadow: 0 0 0 0 rgba(0,230,118,0.6);
        animation: pulse 1.8s infinite;
    }
    .live-dot.ended { background: var(--gray); animation: none; box-shadow: none; }
    @keyframes pulse {
        0%   { box-shadow: 0 0 0 0 rgba(0,230,118,0.55); }
        70%  { box-shadow: 0 0 0 10px rgba(0,230,118,0); }
        100% { box-shadow: 0 0 0 0 rgba(0,230,118,0); }
    }
    @media (prefers-reduced-motion: reduce) {
        .live-dot { animation: none; }
    }
    .status-word {
        font-family: 'Oswald', sans-serif;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.4px;
        text-transform: uppercase;
        color: var(--green);
    }
    .status-word.ended { color: var(--text-mute); }

    .team-row {
        display: flex;
        justify-content: space-between;
        align-items: baseline;
        padding: 10px 0;
        border-bottom: 1px solid var(--line);
    }
    .team-row:last-of-type { border-bottom: none; }
    .team-name {
        color: var(--text);
        font-size: 18px;
        font-weight: 700;
        font-family: 'Oswald', sans-serif;
        letter-spacing: 0.3px;
    }
    .team-score {
        color: var(--orange);
        font-size: 22px;
        font-weight: 700;
        font-family: 'JetBrains Mono', monospace;
        font-variant-numeric: tabular-nums;
        text-shadow: 0 0 14px rgba(255,138,61,0.35);
    }
    .team-overs {
        color: var(--text-mute);
        font-size: 12px;
        margin-left: 8px;
        font-family: 'JetBrains Mono', monospace;
    }
    .match-status-text {
        color: var(--cyan);
        font-size: 13px;
        font-weight: 500;
        margin-top: 14px;
    }
    .venue-text {
        color: var(--text-mute);
        font-size: 12px;
        margin-top: 8px;
    }

    .divider-line {
        border-top: 1px solid var(--line);
        margin: 26px 0 16px 0;
    }
    .foot-caption {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        color: var(--text-mute);
    }

    /* Dataframe wrapper polish */
    [data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
    </style>

    <div class="floodlight-bar"></div>
    """,
    unsafe_allow_html=True,
)


def run_athena_query(query: str) -> pd.DataFrame:
    response = athena_client.start_query_execution(
        QueryString=query,
        QueryExecutionContext={"Database": ATHENA_DATABASE},
        ResultConfiguration={"OutputLocation": ATHENA_OUTPUT_LOCATION},
    )
    query_execution_id = response["QueryExecutionId"]

    while True:
        status = athena_client.get_query_execution(QueryExecutionId=query_execution_id)
        state = status["QueryExecution"]["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)

    if state != "SUCCEEDED":
        reason = status["QueryExecution"]["Status"].get("StateChangeReason", "Unknown error")
        raise RuntimeError(f"Athena query failed: {reason}")

    result = athena_client.get_query_results(QueryExecutionId=query_execution_id)
    rows = result["ResultSet"]["Rows"]

    if not rows:
        return pd.DataFrame()

    columns = [col.get("VarCharValue", "") for col in rows[0]["Data"]]
    data = []
    for row in rows[1:]:
        data.append([col.get("VarCharValue", "") for col in row["Data"]])

    return pd.DataFrame(data, columns=columns)


def parse_score(score_str: str):
    """
    Input jaisa: [{inning=Team A Inning 1, o=20.0, r=197, w=5}, {...}]
    Output: [{"inning": "Team A Inning 1", "overs": "20.0", "runs": "197", "wickets": "5"}, ...]
    """
    if not score_str or score_str in ("[]", "None", ""):
        return []

    inner = score_str.strip()[1:-1]  # remove [ and ]
    blocks = re.findall(r"\{([^}]*)\}", inner)

    parsed = []
    for block in blocks:
        entry = {}
        for pair in block.split(", "):
            if "=" not in pair:
                continue
            key, _, value = pair.partition("=")
            entry[key.strip()] = value.strip()
        if entry:
            parsed.append(entry)
    return parsed


def team_abbrev(name: str) -> str:
    """Team name ka short display banata hai agar bohot lamba ho."""
    return name.replace(" Inning 1", "").replace(" Inning 2", "")


# ---------------------------------------------------------------------------
# HERO
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-row" style="margin-bottom: 22px;">
        <span class="hero-mark">🏏</span>
        <span class="hero-title">Cricket Pipeline Dashboard</span>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_live, tab_matches, tab_series = st.tabs(["  LIVE SCORES", "  MATCHES", "🏆  SERIES"])


with tab_live:
    col1, col2 = st.columns([5, 1])
    with col1:
        st.markdown('<div class="section-label">Recent Snapshot (last 3 days)</div>', unsafe_allow_html=True)
    with col2:
        if st.button("🔄 Refresh", use_container_width=True):
            st.cache_data.clear()

    @st.cache_data(ttl=60)
    def get_todays_matches():
        query = """
            SELECT match_id, match_name, status, match_started, match_ended, match_date
            FROM matches
            WHERE date(match_date) BETWEEN date_add('day', -3, current_date) AND date_add('day', 1, current_date)
        """
        return run_athena_query(query)

    try:
        today_df = get_todays_matches()
        total_today = len(today_df)
        if total_today > 0:
            started = today_df["match_started"].astype(str).str.lower() == "true"
            ended = today_df["match_ended"].astype(str).str.lower() == "true"
            live_count = int((started & ~ended).sum())
            finished_count = int(ended.sum())
            upcoming_count = int((~started).sum())
        else:
            started = pd.Series(dtype=bool)
            ended = pd.Series(dtype=bool)
            live_count = finished_count = upcoming_count = 0

        st.markdown(
            f"""
            <div class="stat-row">
                <div class="stat-chip stat-chip--total"><div class="stat-value">{total_today}</div><div class="stat-label">Today Total</div></div>
                <div class="stat-chip stat-chip--live"><div class="stat-value">{live_count}</div><div class="stat-label">Live Now</div></div>
                <div class="stat-chip stat-chip--upcoming"><div class="stat-value">{upcoming_count}</div><div class="stat-label">Upcoming</div></div>
                <div class="stat-chip stat-chip--finished"><div class="stat-value">{finished_count}</div><div class="stat-label">Finished</div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    except Exception as e:
        st.error(f"Athena query mein error aya: {e}")

    st.markdown('<div class="section-label">Live Match Scores</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=60)
    def get_live_scores():
        query = """
            SELECT match_id, match_name, teams, score, status, venue, match_ended
            FROM live_scorecards
            WHERE date(match_date) BETWEEN date_add('day', -1, current_date) AND current_date
        """
        return run_athena_query(query)

    @st.cache_data(ttl=60)
    def get_full_scorecards():
        query = "SELECT match_id, full_data_json FROM full_scorecard"
        try:
            return run_athena_query(query)
        except Exception:
            # Table shayad abhi tak exist nahi karti (pehla live match hone ka wait hai)
            return pd.DataFrame()

    def render_full_scorecard(match_id: str, scorecard_lookup: dict):
        """Batsman/bowler level detail render karta hai, agar available ho."""
        raw = scorecard_lookup.get(match_id)
        if not raw:
            return
        try:
            data = json.loads(raw)
        except Exception:
            return

        innings_list = data.get("scorecard") or []
        if not innings_list:
            return

        with st.expander("📋 Full Scorecard (batsmen & bowlers)"):
            for inn in innings_list:
                inn_name = inn.get("inning", "Innings")
                st.markdown(f"**{inn_name}**")

                batting = inn.get("batting") or []
                if batting:
                    bat_rows = []
                    for b in batting:
                        batsman = b.get("batsman") or {}
                        name = batsman.get("name") if isinstance(batsman, dict) else str(batsman)
                        bat_rows.append({
                            "Batsman": name or "-",
                            "R": b.get("r", "-"),
                            "B": b.get("b", "-"),
                            "4s": b.get("4s", "-"),
                            "6s": b.get("6s", "-"),
                            "SR": b.get("sr", "-"),
                            "Dismissal": b.get("dismissal-text", b.get("dismissal_text", "")),
                        })
                    st.dataframe(pd.DataFrame(bat_rows), use_container_width=True, hide_index=True)

                bowling = inn.get("bowling") or []
                if bowling:
                    bowl_rows = []
                    for bw in bowling:
                        bowler = bw.get("bowler") or {}
                        name = bowler.get("name") if isinstance(bowler, dict) else str(bowler)
                        bowl_rows.append({
                            "Bowler": name or "-",
                            "O": bw.get("o", "-"),
                            "M": bw.get("m", "-"),
                            "R": bw.get("r", "-"),
                            "W": bw.get("w", "-"),
                            "Econ": bw.get("eco", "-"),
                        })
                    st.dataframe(pd.DataFrame(bowl_rows), use_container_width=True, hide_index=True)

    try:
        live_df = get_live_scores()
        full_scorecard_df = get_full_scorecards()
        scorecard_lookup = {}
        if not full_scorecard_df.empty:
            fsc_unique = full_scorecard_df.drop_duplicates(subset=["match_id"], keep="last")
            scorecard_lookup = dict(zip(fsc_unique["match_id"], fsc_unique["full_data_json"]))

        if live_df.empty:
            st.info("🕒 Abhi koi live match data nahi hai. Match k time live Lambda enable karo.")
        else:
            live_df_unique = live_df.drop_duplicates(subset=["match_id"], keep="last")

            for _, row in live_df_unique.iterrows():
                innings = parse_score(row.get("score", ""))
                is_ended = str(row.get("match_ended", "false")).lower() == "true"

                card_class = "is-finished" if is_ended else "is-live"
                dot_class = "ended" if is_ended else ""
                word_class = "ended" if is_ended else ""
                status_word = "FINISHED" if is_ended else "LIVE"

                card_html = f"<div class='match-card {card_class}'>"
                card_html += f"<div class='match-title'>{row['match_name']}</div>"
                card_html += (
                    "<div class='status-row'>"
                    f"<span class='live-dot {dot_class}'></span>"
                    f"<span class='status-word {word_class}'>{status_word}</span>"
                    "</div>"
                )

                if innings:
                    for inn in innings:
                        team = team_abbrev(inn.get("inning", "Team"))
                        runs = inn.get("r", "-")
                        wickets = inn.get("w", "-")
                        overs = inn.get("o", "-")
                        card_html += (
                            "<div class='team-row'>"
                            f"<span class='team-name'>{team}</span>"
                            f"<span><span class='team-score'>{runs}/{wickets}</span>"
                            f"<span class='team-overs'>({overs} ov)</span></span>"
                            "</div>"
                        )
                else:
                    card_html += "<div class='match-status-text'>Toss done — score not yet available</div>"

                card_html += f"<div class='match-status-text'>{row['status']}</div>"
                if row.get("venue"):
                    card_html += f"<div class='venue-text'>📍 {row['venue']}</div>"
                card_html += "</div>"

                st.markdown(card_html, unsafe_allow_html=True)
                render_full_scorecard(row.get("match_id"), scorecard_lookup)
    except Exception as e:
        st.error(f"Athena query mein error aya: {e}")

    # Finished matches — shown regardless of whether anything is live right now,
    # so results are visible even between live matches. If the match was
    # polled while live, we also show its final team scores (from
    # live_scorecards), not just the result text.
    try:
        if total_today > 0:
            finished_df = today_df[ended].copy()
            if not finished_df.empty:
                scores_lookup = {}
                if "live_df" in dir() and not live_df.empty:
                    scores_lookup = dict(zip(live_df["match_id"], live_df["score"]))

                st.markdown('<div class="section-label" style="margin-top: 26px;">Recently Finished</div>', unsafe_allow_html=True)
                for _, frow in finished_df.iterrows():
                    card_html = "<div class='match-card is-finished'>"
                    card_html += f"<div class='match-title'>{frow['match_name']}</div>"
                    card_html += (
                        "<div class='status-row'>"
                        "<span class='live-dot ended'></span>"
                        "<span class='status-word ended'>FINISHED</span>"
                        "</div>"
                    )

                    final_innings = parse_score(scores_lookup.get(frow.get("match_id"), ""))
                    if final_innings:
                        for inn in final_innings:
                            team = team_abbrev(inn.get("inning", "Team"))
                            runs = inn.get("r", "-")
                            wickets = inn.get("w", "-")
                            overs = inn.get("o", "-")
                            card_html += (
                                "<div class='team-row'>"
                                f"<span class='team-name'>{team}</span>"
                                f"<span><span class='team-score'>{runs}/{wickets}</span>"
                                f"<span class='team-overs'>({overs} ov)</span></span>"
                                "</div>"
                            )

                    card_html += f"<div class='match-status-text'>{frow['status']}</div>"
                    card_html += "</div>"

                    st.markdown(card_html, unsafe_allow_html=True)
                    render_full_scorecard(frow.get("match_id"), scorecard_lookup if "scorecard_lookup" in dir() else {})
    except Exception as e:
        st.error(f"Finished matches load karne mein error aya: {e}")

def format_teams(teams_str: str) -> str:
    """'[South Africa, Bangladesh]' jaisi raw list ko 'South Africa vs Bangladesh' banata hai."""
    if not teams_str:
        return teams_str
    inner = teams_str.strip()
    if inner.startswith("[") and inner.endswith("]"):
        inner = inner[1:-1]
    parts = [p.strip() for p in inner.split(",") if p.strip()]
    return " vs ".join(parts) if parts else teams_str


def format_type(match_type: str) -> str:
    """'t20' -> 'T20', 'odi' -> 'ODI', 'test' -> 'Test'."""
    if not match_type:
        return match_type
    known = {"t20": "T20", "t10": "T10", "odi": "ODI", "test": "Test", "odm": "ODM", "t20i": "T20I"}
    return known.get(match_type.strip().lower(), match_type.strip().title())


with tab_matches:
    st.markdown('<div class="section-label">Upcoming &amp; Recent Matches</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=300)
    def get_matches():
        query = """
            SELECT match_name, match_type, teams, match_date, venue
            FROM matches
            ORDER BY match_date DESC
            LIMIT 50
        """
        return run_athena_query(query)

    try:
        matches_df = get_matches()
        if matches_df.empty:
            st.info("Koi match data nahi mila.")
        else:
            display_df = matches_df.copy()
            display_df["teams"] = display_df["teams"].apply(format_teams)
            display_df["match_type"] = display_df["match_type"].apply(format_type)

            total = len(display_df)
            format_counts = display_df["match_type"].value_counts()

            stat_chips = f"""
            <div class="stat-row">
                <div class="stat-chip"><div class="stat-value">{total}</div><div class="stat-label">Total</div></div>
            """
            for fmt, cnt in format_counts.items():
                stat_chips += f"""<div class="stat-chip"><div class="stat-value">{cnt}</div><div class="stat-label">{fmt}</div></div>"""
            stat_chips += "</div>"
            st.markdown(stat_chips, unsafe_allow_html=True)

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "match_name": st.column_config.TextColumn("Match", width="large"),
                    "match_type": st.column_config.TextColumn("Format", width="small"),
                    "teams": st.column_config.TextColumn("Fixture", width="medium"),
                    "match_date": st.column_config.TextColumn("Date", width="small"),
                    "venue": st.column_config.TextColumn("Venue", width="medium"),
                },
            )
    except Exception as e:
        st.error(f"Athena query mein error aya: {e}")

with tab_series:
    st.markdown('<div class="section-label">Series &amp; Tournaments</div>', unsafe_allow_html=True)

    @st.cache_data(ttl=300)
    def get_series():
        query = """
            SELECT series_name, start_date, end_date, odi_count, t20_count, test_count
            FROM series
            ORDER BY start_date DESC
            LIMIT 50
        """
        return run_athena_query(query)

    try:
        series_df = get_series()
        if series_df.empty:
            st.info("Koi series data nahi mila.")
        else:
            st.dataframe(
                series_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "series_name": st.column_config.TextColumn("Series", width="large"),
                    "start_date": st.column_config.TextColumn("Start"),
                    "end_date": st.column_config.TextColumn("End"),
                    "odi_count": st.column_config.NumberColumn("ODIs"),
                    "t20_count": st.column_config.NumberColumn("T20s"),
                    "test_count": st.column_config.NumberColumn("Tests"),
                },
            )
    except Exception as e:
        st.error(f"Athena query mein error aya: {e}")

st.markdown("<div class='divider-line'></div>", unsafe_allow_html=True)
st.markdown(
    "<div class='foot-caption'>Built on AWS Lambda · S3 · Glue · Athena — CricketData.org free tier</div>",
    unsafe_allow_html=True,
)