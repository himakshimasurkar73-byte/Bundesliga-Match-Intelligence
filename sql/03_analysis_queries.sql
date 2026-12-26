-- =====================================================
-- Bundesliga Match Intelligence
-- Query 1: Calculate League Standings
-- =====================================================

WITH team_results AS (

    -- Home team results
    SELECT
        league_id,
        season,
        home_team_id AS team_id,
        home_goals AS goals_for,
        away_goals AS goals_against,
        CASE
            WHEN home_goals > away_goals THEN 3
            WHEN home_goals = away_goals THEN 1
            ELSE 0
        END AS points,
        CASE WHEN home_goals > away_goals THEN 1 ELSE 0 END AS wins,
        CASE WHEN home_goals = away_goals THEN 1 ELSE 0 END AS draws,
        CASE WHEN home_goals < away_goals THEN 1 ELSE 0 END AS losses
    FROM fact_match
    WHERE home_goals IS NOT NULL
      AND away_goals IS NOT NULL

    UNION ALL

    -- Away team results
    SELECT
        league_id,
        season,
        away_team_id AS team_id,
        away_goals AS goals_for,
        home_goals AS goals_against,
        CASE
            WHEN away_goals > home_goals THEN 3
            WHEN away_goals = home_goals THEN 1
            ELSE 0
        END AS points,
        CASE WHEN away_goals > home_goals THEN 1 ELSE 0 END AS wins,
        CASE WHEN away_goals = home_goals THEN 1 ELSE 0 END AS draws,
        CASE WHEN away_goals < home_goals THEN 1 ELSE 0 END AS losses
    FROM fact_match
    WHERE home_goals IS NOT NULL
      AND away_goals IS NOT NULL
),

standings AS (
    SELECT
        league_id,
        season,
        team_id,
        COUNT(*) AS played,
        SUM(wins) AS wins,
        SUM(draws) AS draws,
        SUM(losses) AS losses,
        SUM(goals_for) AS goals_for,
        SUM(goals_against) AS goals_against,
        SUM(goals_for) - SUM(goals_against) AS goal_difference,
        SUM(points) AS points
    FROM team_results
    GROUP BY league_id, season, team_id
)

SELECT
    l.league_name,
    s.season,
    RANK() OVER (
        PARTITION BY s.league_id, s.season
        ORDER BY
            s.points DESC,
            s.goal_difference DESC,
            s.goals_for DESC
    ) AS position,
    t.team_name,
    s.played,
    s.wins,
    s.draws,
    s.losses,
    s.goals_for,
    s.goals_against,
    s.goal_difference,
    s.points
FROM standings s
JOIN dim_league l ON s.league_id = l.league_id
JOIN dim_team t ON s.team_id = t.team_id
ORDER BY
    l.league_name,
    s.season,
    position;
    -- Query 2: Compact standings summary
WITH team_results AS (
    SELECT league_id, season, home_team_id AS team_id,
           home_goals AS gf, away_goals AS ga,
           CASE
               WHEN home_goals > away_goals THEN 3
               WHEN home_goals = away_goals THEN 1
               ELSE 0
           END AS points
    FROM fact_match
    WHERE home_goals IS NOT NULL AND away_goals IS NOT NULL

    UNION ALL

    SELECT league_id, season, away_team_id AS team_id,
           away_goals AS gf, home_goals AS ga,
           CASE
               WHEN away_goals > home_goals THEN 3
               WHEN away_goals = home_goals THEN 1
               ELSE 0
           END AS points
    FROM fact_match
    WHERE home_goals IS NOT NULL AND away_goals IS NOT NULL
),
standings AS (
    SELECT league_id, season, team_id,
           COUNT(*) AS played,
           SUM(points) AS points
    FROM team_results
    GROUP BY league_id, season, team_id
)
SELECT
    l.league_name,
    s.season,
    COUNT(*) AS teams,
    MIN(s.played) AS minimum_matches_per_team,
    MAX(s.played) AS maximum_matches_per_team,
    MAX(s.points) AS highest_points
FROM standings s
JOIN dim_league l ON l.league_id = s.league_id
GROUP BY l.league_name, s.season
ORDER BY l.league_name, s.season;
-- =====================================================
-- Query 3: Historical Bundesliga 1 Relegation Analysis
-- =====================================================

WITH team_results AS (
    SELECT
        league_id,
        season,
        home_team_id AS team_id,
        home_goals AS goals_for,
        away_goals AS goals_against,
        CASE
            WHEN home_goals > away_goals THEN 3
            WHEN home_goals = away_goals THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE home_goals IS NOT NULL
      AND away_goals IS NOT NULL

    UNION ALL

    SELECT
        league_id,
        season,
        away_team_id AS team_id,
        away_goals AS goals_for,
        home_goals AS goals_against,
        CASE
            WHEN away_goals > home_goals THEN 3
            WHEN away_goals = home_goals THEN 1
            ELSE 0
        END AS points
    FROM fact_match
    WHERE home_goals IS NOT NULL
      AND away_goals IS NOT NULL
),
standings AS (
    SELECT
        league_id,
        season,
        team_id,
        COUNT(*) AS played,
        SUM(points) AS points,
        SUM(goals_for) - SUM(goals_against) AS goal_difference,
        SUM(goals_for) AS goals_for
    FROM team_results
    GROUP BY league_id, season, team_id
),
ranked_standings AS (
    SELECT
        l.league_name,
        s.season,
        t.team_name,
        s.played,
        s.points,
        s.goal_difference,
        RANK() OVER (
            PARTITION BY s.league_id, s.season
            ORDER BY
                s.points ASC,
                s.goal_difference ASC,
                s.goals_for ASC
        ) AS bottom_rank
    FROM standings s
    JOIN dim_league l
        ON l.league_id = s.league_id
    JOIN dim_team t
        ON t.team_id = s.team_id
    WHERE l.league_name = 'Bundesliga 1'
)
SELECT
    league_name,
    season,
    bottom_rank AS position_from_bottom,
    team_name,
    played,
    points,
    goal_difference,
    CASE
        WHEN bottom_rank <= 2 THEN 'Direct Relegation Zone'
        WHEN bottom_rank = 3 THEN 'Playoff / Relegation Risk'
        ELSE 'Outside Relegation Zone'
    END AS relegation_status
FROM ranked_standings
WHERE bottom_rank <= 3
ORDER BY season, bottom_rank;