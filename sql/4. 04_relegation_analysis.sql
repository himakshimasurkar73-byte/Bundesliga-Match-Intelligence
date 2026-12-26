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
        SUM(goals_for) - SUM(goals_against)
            AS goal_difference,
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
        ROW_NUMBER() OVER (
            PARTITION BY s.league_id, s.season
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
    league_name,
    season,
    19 - bottom_rank AS position,
    team_name,
    played,
    points,
    goal_difference,
    CASE
        WHEN bottom_rank <= 2
            THEN 'Direct Relegation Zone'
        WHEN bottom_rank = 3
            THEN 'Playoff / Relegation Risk'
        ELSE 'Outside Relegation Zone'
    END AS relegation_status
FROM ranked_standings
WHERE bottom_rank <= 3
ORDER BY season, bottom_rank;