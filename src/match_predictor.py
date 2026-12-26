import math
import pandas as pd
from sqlalchemy import text
from src.pipeline import engine

HOME_ADVANTAGE = 60
DRAW_BASE = 0.27


def predict_match(home_team, away_team):
    query = text("""
        SELECT
            t.team_name,
            AVG(e.home_elo_after) AS home_elo,
            AVG(e.away_elo_after) AS away_elo
        FROM dim_team t
        JOIN fact_match m
            ON t.team_id = m.home_team_id
            OR t.team_id = m.away_team_id
        JOIN elo_history e ON e.match_id = m.match_id
        WHERE t.team_name IN (:home_team, :away_team)
        GROUP BY t.team_name
    """)

    with engine.connect() as connection:
        rows = connection.execute(
            query,
            {"home_team": home_team, "away_team": away_team}
        ).fetchall()

    ratings = {row[0]: float(row[1] or row[2] or 1500) for row in rows}

    if home_team not in ratings or away_team not in ratings:
        print("One or both teams were not found.")
        return

    home_elo = ratings[home_team] + HOME_ADVANTAGE
    away_elo = ratings[away_team]

    expected_home = 1 / (1 + 10 ** ((away_elo - home_elo) / 400))
    expected_away = 1 - expected_home

    draw_probability = DRAW_BASE * (
        1 - abs(expected_home - expected_away)
    )

    home_win = max(0, expected_home - draw_probability / 2)
    away_win = max(0, expected_away - draw_probability / 2)

    total = home_win + draw_probability + away_win
    home_win = home_win / total * 100
    draw_probability = draw_probability / total * 100
    away_win = away_win / total * 100

    print("\n⚽ BUNDESLIGA MATCH PREDICTION")
    print("-" * 38)
    print(f"Home Team: {home_team}")
    print(f"Away Team: {away_team}")
    print("-" * 38)
    print(f"Home Win: {home_win:.2f}%")
    print(f"Draw:     {draw_probability:.2f}%")
    print(f"Away Win: {away_win:.2f}%")
    print("-" * 38)
    print("Note: These are estimates, not guaranteed results.")


if __name__ == "__main__":
    print("Bundesliga Match Predictor")
    print("Enter the exact team names from your database.\n")

    home = input("Enter home team: ").strip()
    away = input("Enter away team: ").strip()

    if home.lower() == away.lower():
        print("Please choose two different teams.")
    else:
        predict_match(home, away)