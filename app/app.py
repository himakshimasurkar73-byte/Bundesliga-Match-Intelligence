import pandas as pd
import streamlit as st
import sys
from pathlib import Path
import streamlit as st

# Add the project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import plotly.express as px
from sqlalchemy import text
from src.pipeline import engine

# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Bundesliga Match Intelligence",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# DARK PURPLE THEME
# ============================================================

st.markdown(
    """
    <style>
    .stApp {
        background-color: #0B0B0F;
        color: #F5F3FA;
    }

    [data-testid="stSidebar"] {
        background-color: #17111F;
    }

    [data-testid="stMetric"] {
        background-color: #17111F;
        border: 1px solid #7042A5;
        padding: 16px;
        border-radius: 12px;
    }

    h1, h2, h3 {
        color: #C9A7FF;
    }

    div.stButton > button {
        background-color: #7042A5;
        color: white;
        border-radius: 8px;
        border: none;
    }

    div.stButton > button:hover {
        background-color: #8B5BC7;
        color: white;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATABASE
# Uses the existing engine from src.pipeline.
# ============================================================

@st.cache_data(ttl=300)
def load_data(query, params=None):
    with engine.connect() as connection:
        return pd.read_sql(
            text(query),
            connection,
            params=params or {},
        )


def show_error(error):
    st.error("Unable to load this section from PostgreSQL.")
    with st.expander("View technical error"):
        st.code(str(error))


# ============================================================
# LATEST ELO RATINGS
#
# IMPORTANT:
# Both joins use the complete match ID condition.
# ============================================================

ELO_RATINGS_QUERY = """
WITH team_ratings AS (

    SELECT
        m.home_team_id AS team_id,
        e.match_id,
        e.home_elo_after AS rating,
        m.match_date
    FROM elo_history e
    JOIN fact_match m
        ON m.match_id = e.match_id

    UNION ALL

    SELECT
        m.away_team_id AS team_id,
        e.match_id,
        e.away_elo_after AS rating,
        m.match_date
    FROM elo_history e
    JOIN fact_match m
        ON m.match_id = e.match_id
),

latest_ratings AS (

    SELECT DISTINCT ON (team_id)
        team_id,
        rating
    FROM team_ratings
    ORDER BY
        team_id,
        match_date DESC,
        match_id DESC
)

SELECT
    t.team_id,
    t.team_name,
    r.rating
FROM latest_ratings r
JOIN dim_team t
    ON t.team_id = r.team_id
ORDER BY r.rating DESC
"""


# ============================================================
# SIDEBAR
# ============================================================

st.sidebar.title("⚽ Bundesliga")
st.sidebar.caption("MATCH INTELLIGENCE")

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Season Standings",
        "Team Elo Ratings",
        "Match Predictor",
        "Relegation Analysis",
        "Data Health",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption("Bundesliga 1 & Bundesliga 2")
st.sidebar.caption("Historical data: 2010–2025")


# ============================================================
# 1. OVERVIEW
# ============================================================

if page == "Overview":

    st.title("⚽ Bundesliga Match Intelligence")

    st.markdown(
        "### Football analytics powered by Python, PostgreSQL and Streamlit"
    )

    st.write(
        "Explore historical match results, league standings, "
        "team Elo ratings and estimated match outcomes."
    )

    try:
        stats = load_data(
            """
            SELECT
                (SELECT COUNT(*) FROM fact_match)
                    AS total_matches,

                (SELECT COUNT(*) FROM dim_team)
                    AS total_teams,

                (SELECT COUNT(*) FROM dim_league)
                    AS total_leagues,

                (SELECT COUNT(*) FROM elo_history)
                    AS elo_records
            """
        )

        row = stats.iloc[0]

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Total Matches",
            f"{int(row['total_matches']):,}",
        )

        c2.metric(
            "Teams",
            f"{int(row['total_teams']):,}",
        )

        c3.metric(
            "Leagues",
            f"{int(row['total_leagues']):,}",
        )

        c4.metric(
            "Elo Records",
            f"{int(row['elo_records']):,}",
        )

    except Exception as error:
        show_error(error)

    st.markdown("---")
    st.subheader("Matches by Season")

    try:
        season_data = load_data(
            """
            SELECT
                season,
                COUNT(*) AS total_matches
            FROM fact_match
            GROUP BY season
            ORDER BY season
            """
        )

        if not season_data.empty:

            fig = px.bar(
                season_data,
                x="season",
                y="total_matches",
                title="Matches by Season",
                labels={
                    "season": "Season",
                    "total_matches": "Total Matches",
                },
                color="total_matches",
                color_continuous_scale="Purples",
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0B0B0F",
                plot_bgcolor="#0B0B0F",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

    except Exception as error:
        show_error(error)


# ============================================================
# 2. SEASON STANDINGS
#
# Uses the actual PostgreSQL columns:
# home_goals and away_goals
# ============================================================

elif page == "Season Standings":

    st.title("🏆 Season Standings")

    st.write(
        "Calculate historical standings from completed match results."
    )

    try:
        leagues = load_data(
            """
            SELECT league_id, league_name
            FROM dim_league
            ORDER BY league_name
            """
        )

        if leagues.empty:
            st.warning("No leagues were found.")

        else:

            league_options = {
                row["league_name"]: int(row["league_id"])
                for _, row in leagues.iterrows()
            }

            selected_league_name = st.selectbox(
                "Select League",
                list(league_options.keys()),
            )

            selected_league_id = league_options[
                selected_league_name
            ]

            seasons = load_data(
                """
                SELECT DISTINCT season
                FROM fact_match
                WHERE league_id = :league_id
                ORDER BY season DESC
                """,
                {"league_id": selected_league_id},
            )

            if seasons.empty:
                st.warning("No seasons were found.")

            else:

                season_values = [
                    int(value)
                    for value in seasons["season"].tolist()
                ]

                selected_season = st.selectbox(
                    "Select Season",
                    season_values,
                )

                standings_query = """
                WITH team_results AS (

                    SELECT
                        home_team_id AS team_id,
                        home_goals AS goals_for,
                        away_goals AS goals_against,

                        CASE
                            WHEN home_goals > away_goals THEN 3
                            WHEN home_goals = away_goals THEN 1
                            ELSE 0
                        END AS points,

                        CASE
                            WHEN home_goals > away_goals THEN 1
                            ELSE 0
                        END AS wins,

                        CASE
                            WHEN home_goals = away_goals THEN 1
                            ELSE 0
                        END AS draws,

                        CASE
                            WHEN home_goals < away_goals THEN 1
                            ELSE 0
                        END AS losses

                    FROM fact_match

                    WHERE league_id = :league_id
                      AND season = :season
                      AND home_goals IS NOT NULL
                      AND away_goals IS NOT NULL

                    UNION ALL

                    SELECT
                        away_team_id AS team_id,
                        away_goals AS goals_for,
                        home_goals AS goals_against,

                        CASE
                            WHEN away_goals > home_goals THEN 3
                            WHEN away_goals = home_goals THEN 1
                            ELSE 0
                        END AS points,

                        CASE
                            WHEN away_goals > home_goals THEN 1
                            ELSE 0
                        END AS wins,

                        CASE
                            WHEN away_goals = home_goals THEN 1
                            ELSE 0
                        END AS draws,

                        CASE
                            WHEN away_goals < home_goals THEN 1
                            ELSE 0
                        END AS losses

                    FROM fact_match

                    WHERE league_id = :league_id
                      AND season = :season
                      AND home_goals IS NOT NULL
                      AND away_goals IS NOT NULL
                )

                SELECT
                    t.team_name AS team,

                    COUNT(*) AS played,

                    SUM(r.wins) AS wins,
                    SUM(r.draws) AS draws,
                    SUM(r.losses) AS losses,

                    SUM(r.goals_for) AS goals_for,
                    SUM(r.goals_against) AS goals_against,

                    SUM(r.goals_for)
                    - SUM(r.goals_against)
                        AS goal_difference,

                    SUM(r.points) AS points

                FROM team_results r

                JOIN dim_team t
                    ON t.team_id = r.team_id

                GROUP BY
                    t.team_id,
                    t.team_name

                ORDER BY
                    points DESC,
                    goal_difference DESC,
                    goals_for DESC,
                    team ASC
                """

                standings = load_data(
                    standings_query,
                    {
                        "league_id": selected_league_id,
                        "season": selected_season,
                    },
                )

                if not standings.empty:

                    standings.insert(
                        0,
                        "position",
                        range(1, len(standings) + 1),
                    )

                    st.subheader(
                        f"{selected_league_name} — {selected_season}"
                    )

                    st.dataframe(
                        standings,
                        hide_index=True,
                        use_container_width=True,
                    )

                    chart_data = standings.sort_values(
                        "points",
                        ascending=True,
                    )

                    fig = px.bar(
                        chart_data,
                        x="points",
                        y="team",
                        orientation="h",
                        title="Points by Team",
                        color="points",
                        color_continuous_scale="Purples",
                    )

                    fig.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="#0B0B0F",
                        plot_bgcolor="#0B0B0F",
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True,
                    )

                    st.caption(
                        "Standings are calculated from available completed "
                        "match results. Tie-break ordering uses points, "
                        "goal difference and goals scored."
                    )

                else:
                    st.warning(
                        "No completed match results were found "
                        "for this league and season."
                    )

    except Exception as error:
        show_error(error)


# ============================================================
# 3. TEAM ELO RATINGS
# ============================================================

elif page == "Team Elo Ratings":

    st.title("📊 Team Elo Ratings")

    st.write(
        "Compare team strength using the historical Elo calculations."
    )

    try:
        ratings = load_data(ELO_RATINGS_QUERY)

        if ratings.empty:

            st.warning("No Elo ratings were found.")

        else:

            c1, c2 = st.columns(2)

            c1.metric(
                "Teams Rated",
                f"{ratings['team_id'].nunique():,}",
            )

            c2.metric(
                "Highest Elo",
                f"{ratings['rating'].max():.2f}",
            )

            st.subheader("Team Ratings")

            display_ratings = ratings[
                ["team_name", "rating"]
            ].rename(
                columns={
                    "team_name": "Team",
                    "rating": "Elo Rating",
                }
            )

            st.dataframe(
                display_ratings.round(
                    {"Elo Rating": 2}
                ),
                hide_index=True,
                use_container_width=True,
            )

            st.subheader("Top 15 Teams")

            top_teams = ratings.head(15).sort_values(
                "rating",
                ascending=True,
            )

            fig = px.bar(
                top_teams,
                x="rating",
                y="team_name",
                orientation="h",
                title="Top 15 Teams by Elo Rating",
                labels={
                    "rating": "Elo Rating",
                    "team_name": "Team",
                },
                color="rating",
                color_continuous_scale="Purples",
            )

            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#0B0B0F",
                plot_bgcolor="#0B0B0F",
            )

            st.plotly_chart(
                fig,
                use_container_width=True,
            )

    except Exception as error:
        show_error(error)


# ============================================================
# 4. MATCH PREDICTOR
# ============================================================

elif page == "Match Predictor":

    st.title("🔮 Match Predictor")

    st.write(
        "Estimate possible match outcomes using the latest Elo ratings."
    )

    st.warning(
        "These probabilities are preliminary estimates from a simplified "
        "Elo-based calculation, not validated or guaranteed predictions."
    )

    try:
        ratings = load_data(ELO_RATINGS_QUERY)

        if ratings.empty or len(ratings) < 2:

            st.warning(
                "At least two teams with Elo ratings are required."
            )

        else:

            team_names = sorted(
                ratings["team_name"].dropna().unique().tolist()
            )

            col1, col2 = st.columns(2)

            with col1:

                home_team = st.selectbox(
                    "Home Team",
                    team_names,
                    index=(
                        team_names.index("FC Bayern München")
                        if "FC Bayern München" in team_names
                        else 0
                    ),
                )

            with col2:

                away_default = (
                    team_names.index("Borussia Dortmund")
                    if "Borussia Dortmund" in team_names
                    else 1
                )

                away_team = st.selectbox(
                    "Away Team",
                    team_names,
                    index=away_default,
                )

            if st.button(
                "Predict Match Outcome",
                use_container_width=True,
            ):

                if home_team == away_team:

                    st.error(
                        "Select two different teams."
                    )

                else:

                    rating_lookup = ratings.set_index(
                        "team_name"
                    )["rating"]

                    home_elo = float(
                        rating_lookup.loc[home_team]
                    )

                    away_elo = float(
                        rating_lookup.loc[away_team]
                    )

                    # Apply a simple home-advantage adjustment.
                    adjusted_home_elo = home_elo + 60

                    expected_home = 1 / (
                        1 + 10 ** (
                            (away_elo - adjusted_home_elo) / 400
                        )
                    )

                    expected_away = 1 / (
                        1 + 10 ** (
                            (adjusted_home_elo - away_elo) / 400
                        )
                    )

                    draw_probability = (
                        0.27
                        * (
                            1
                            - abs(
                                expected_home - expected_away
                            )
                        )
                    )

                    home_probability = (
                        expected_home
                        * (1 - draw_probability)
                    )

                    away_probability = (
                        expected_away
                        * (1 - draw_probability)
                    )

                    total = (
                        home_probability
                        + draw_probability
                        + away_probability
                    )

                    home_probability /= total
                    draw_probability /= total
                    away_probability /= total

                    st.markdown("---")

                    st.subheader(
                        f"{home_team} vs {away_team}"
                    )

                    c1, c2, c3 = st.columns(3)

                    c1.metric(
                        "🏠 Home Win",
                        f"{home_probability * 100:.2f}%",
                    )

                    c2.metric(
                        "🤝 Draw",
                        f"{draw_probability * 100:.2f}%",
                    )

                    c3.metric(
                        "✈️ Away Win",
                        f"{away_probability * 100:.2f}%",
                    )

                    prediction_data = pd.DataFrame(
                        {
                            "Outcome": [
                                f"{home_team} Win",
                                "Draw",
                                f"{away_team} Win",
                            ],
                            "Probability": [
                                home_probability * 100,
                                draw_probability * 100,
                                away_probability * 100,
                            ],
                        }
                    )

                    fig = px.bar(
                        prediction_data,
                        x="Outcome",
                        y="Probability",
                        title="Estimated Outcome Probabilities",
                        color="Outcome",
                        color_discrete_sequence=[
                            "#7042A5",
                            "#C9A7FF",
                            "#8B5BC7",
                        ],
                    )

                    fig.update_layout(
                        template="plotly_dark",
                        paper_bgcolor="#0B0B0F",
                        plot_bgcolor="#0B0B0F",
                        showlegend=False,
                        yaxis_range=[0, 100],
                    )

                    st.plotly_chart(
                        fig,
                        use_container_width=True,
                    )

                    st.caption(
                        f"Home Elo: {home_elo:.2f} | "
                        f"Away Elo: {away_elo:.2f} | "
                        "Home advantage: +60 Elo points."
                    )

    except Exception as error:
        show_error(error)

# ============================================================
# 5. RELEGATION ANALYSIS
# ============================================================

elif page == "Relegation Analysis":

    st.title("🚨 Relegation Analysis")

    st.markdown(
        "### Historical Bundesliga 1 Relegation Risk"
    )

    st.write(
        "Explore the three teams at the bottom of the table "
        "for each season and identify the relegation zone."
    )

    st.info(
        "In this analysis, positions 17–18 represent direct "
        "relegation, while position 16 represents playoff risk."
    )

    try:
        # Get available Bundesliga 1 seasons
        seasons = load_data(
            """
            SELECT DISTINCT m.season
            FROM fact_match m
            JOIN dim_league l
                ON l.league_id = m.league_id
            WHERE l.league_name = 'Bundesliga 1'
            ORDER BY m.season DESC
            """
        )

        if seasons.empty:
            st.warning(
                "No Bundesliga 1 seasons were found."
            )

        else:
            season_options = [
                int(season)
                for season in seasons["season"].tolist()
            ]

            selected_season = st.selectbox(
                "Select Season",
                season_options
            )

            relegation_query = """
            WITH team_results AS (

                SELECT
                    m.league_id,
                    m.season,
                    m.home_team_id AS team_id,
                    m.home_goals AS goals_for,
                    m.away_goals AS goals_against,

                    CASE
                        WHEN m.home_goals > m.away_goals
                            THEN 3
                        WHEN m.home_goals = m.away_goals
                            THEN 1
                        ELSE 0
                    END AS points

                FROM fact_match m

                WHERE m.home_goals IS NOT NULL
                  AND m.away_goals IS NOT NULL

                UNION ALL

                SELECT
                    m.league_id,
                    m.season,
                    m.away_team_id AS team_id,
                    m.away_goals AS goals_for,
                    m.home_goals AS goals_against,

                    CASE
                        WHEN m.away_goals > m.home_goals
                            THEN 3
                        WHEN m.away_goals = m.home_goals
                            THEN 1
                        ELSE 0
                    END AS points

                FROM fact_match m

                WHERE m.home_goals IS NOT NULL
                  AND m.away_goals IS NOT NULL
            ),

            standings AS (

                SELECT
                    league_id,
                    season,
                    team_id,
                    COUNT(*) AS played,
                    SUM(points) AS points,
                    SUM(goals_for) AS goals_for,
                    SUM(goals_for)
                        - SUM(goals_against)
                        AS goal_difference

                FROM team_results

                WHERE season = :season

                GROUP BY
                    league_id,
                    season,
                    team_id
            ),

            ranked_standings AS (

                SELECT
                    l.league_name,
                    s.season,
                    t.team_name,
                    s.played,
                    s.points,
                    s.goals_for,
                    s.goal_difference,

                    ROW_NUMBER() OVER (
                        PARTITION BY
                            s.league_id,
                            s.season

                        ORDER BY
                            s.points ASC,
                            s.goal_difference ASC,
                            s.goals_for ASC,
                            t.team_name ASC
                    ) AS bottom_rank

                FROM standings s

                JOIN dim_league l
                    ON l.league_id = s.league_id

                JOIN dim_team t
                    ON t.team_id = s.team_id

                WHERE l.league_name = 'Bundesliga 1'
            )

            SELECT
                19 - bottom_rank AS position,
                team_name AS team,
                played,
                points,
                goal_difference,

                CASE
                    WHEN bottom_rank <= 2
                        THEN 'Direct Relegation Zone'
                    WHEN bottom_rank = 3
                        THEN 'Playoff / Relegation Risk'
                END AS relegation_status

            FROM ranked_standings

            WHERE bottom_rank <= 3

            ORDER BY bottom_rank DESC
            """

            relegation_data = load_data(
                relegation_query,
                {"season": selected_season}
            )

            if relegation_data.empty:

                st.warning(
                    "No completed match data was found "
                    "for the selected season."
                )

            else:
                st.subheader(
                    f"Relegation Zone — {selected_season}"
                )

                # Summary metrics
                direct_count = (
                    relegation_data["relegation_status"]
                    == "Direct Relegation Zone"
                ).sum()

                playoff_count = (
                    relegation_data["relegation_status"]
                    == "Playoff / Relegation Risk"
                ).sum()

                c1, c2, c3 = st.columns(3)

                c1.metric(
                    "Teams in Relegation Analysis",
                    len(relegation_data)
                )

                c2.metric(
                    "Direct Relegation Positions",
                    int(direct_count)
                )

                c3.metric(
                    "Playoff Risk Positions",
                    int(playoff_count)
                )

                st.markdown("---")

                # Relegation table
                st.subheader("Bottom Three Teams")

                st.dataframe(
                    relegation_data[
                        [
                            "position",
                            "team",
                            "played",
                            "points",
                            "goal_difference",
                            "relegation_status",
                        ]
                    ],
                    hide_index=True,
                    use_container_width=True
                )

                # Points comparison chart
                st.subheader(
                    "Points Comparison — Relegation Zone"
                )

                chart_data = relegation_data.sort_values(
                    "position",
                    ascending=True
                )

                fig = px.bar(
                    chart_data,
                    x="points",
                    y="team",
                    orientation="h",
                    color="relegation_status",
                    title=(
                        f"Bottom Three Teams — {selected_season}"
                    ),
                    labels={
                        "points": "League Points",
                        "team": "Team",
                        "relegation_status": "Status",
                    },
                    color_discrete_map={
                        "Direct Relegation Zone": "#7042A5",
                        "Playoff / Relegation Risk": "#C9A7FF",
                    },
                )

                fig.update_layout(
                    template="plotly_dark",
                    paper_bgcolor="#0B0B0F",
                    plot_bgcolor="#0B0B0F",
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.caption(
                    "This page identifies the bottom three teams "
                    "from the available match results. It is a "
                    "historical standings analysis, not a prediction "
                    "of future relegation."
                )

    except Exception as error:
        show_error(error)
# ============================================================
# 5. DATA HEALTH
# ============================================================

elif page == "Data Health":

    st.title("🩺 Data Health")

    st.write(
        "Check match scores, team IDs and Elo history in PostgreSQL."
    )

    try:

        match_health = load_data(
            """
            SELECT
                COUNT(*) AS total_matches,

                COUNT(*) FILTER (
                    WHERE home_goals IS NULL
                       OR away_goals IS NULL
                ) AS matches_missing_scores,

                COUNT(*) FILTER (
                    WHERE home_team_id IS NULL
                       OR away_team_id IS NULL
                ) AS matches_missing_teams

            FROM fact_match
            """
        )

        elo_health = load_data(
            """
            SELECT
                COUNT(*) AS elo_records,
                COUNT(DISTINCT match_id) AS unique_matches
            FROM elo_history
            """
        )

        match_row = match_health.iloc[0]
        elo_row = elo_health.iloc[0]

        total_matches = int(
            match_row["total_matches"]
        )

        missing_scores = int(
            match_row["matches_missing_scores"]
        )

        missing_teams = int(
            match_row["matches_missing_teams"]
        )

        elo_records = int(
            elo_row["elo_records"]
        )

        unique_elo_matches = int(
            elo_row["unique_matches"]
        )

        checks = [
            (
                "Match records exist",
                total_matches > 0,
                f"{total_matches:,} matches",
            ),
            (
                "Match scores are complete",
                missing_scores == 0,
                f"{missing_scores:,} matches missing scores",
            ),
            (
                "Team IDs are complete",
                missing_teams == 0,
                f"{missing_teams:,} matches missing team IDs",
            ),
            (
                "Elo history exists",
                elo_records > 0,
                f"{elo_records:,} Elo records",
            ),
            (
                "Elo match IDs are unique",
                elo_records == unique_elo_matches,
                f"{unique_elo_matches:,} distinct match IDs",
            ),
        ]

        passed = 0

        for name, success, details in checks:

            if success:

                st.success(
                    f"✅ {name}: {details}"
                )

                passed += 1

            else:

                st.error(
                    f"❌ {name}: {details}"
                )

        st.markdown("---")

        c1, c2 = st.columns(2)

        c1.metric(
            "Checks Passed",
            f"{passed}/{len(checks)}",
        )

        c2.metric(
            "Checks Passing",
            f"{passed / len(checks) * 100:.0f}%",
        )

        st.caption(
            "These checks cover selected database conditions, "
            "not every possible data-quality issue."
        )

    except Exception as error:
        show_error(error)


# ============================================================
# FOOTER
# ============================================================

st.sidebar.markdown("---")
st.sidebar.caption("Bundesliga Match Intelligence")
st.sidebar.caption("Python • PostgreSQL • Streamlit")
