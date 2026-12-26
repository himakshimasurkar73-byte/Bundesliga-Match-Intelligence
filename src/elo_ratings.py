import pandas as pd
from sqlalchemy import text

from src.pipeline import engine


INITIAL_ELO = 1500
K_FACTOR = 20
HOME_ADVANTAGE = 60


def expected_score(rating_a, rating_b):
    """Calculate the expected score for team A."""
    return 1 / (1 + 10 ** ((rating_b - rating_a) / 400))


def calculate_elo():
    query = """
        SELECT
            l.league_code,
            m.season,
            m.match_date,
            m.match_id,
            home.team_name AS home_team,
            away.team_name AS away_team,
            m.home_goals,
            m.away_goals
        FROM fact_match m
        JOIN dim_league l
            ON l.league_id = m.league_id
        JOIN dim_team home
            ON home.team_id = m.home_team_id
        JOIN dim_team away
            ON away.team_id = m.away_team_id
        WHERE m.home_goals IS NOT NULL
          AND m.away_goals IS NOT NULL
        ORDER BY
            m.match_date,
            m.match_id;
    """

    with engine.connect() as connection:
        matches = pd.read_sql(text(query), connection)

    if matches.empty:
        print("No completed matches found.")
        return

    ratings = {}
    results = []

    for _, match in matches.iterrows():
        home = match["home_team"]
        away = match["away_team"]

        home_rating = ratings.get(home, INITIAL_ELO)
        away_rating = ratings.get(away, INITIAL_ELO)

        expected_home = expected_score(
            home_rating + HOME_ADVANTAGE,
            away_rating
        )

        expected_away = 1 - expected_home

        if match["home_goals"] > match["away_goals"]:
            actual_home, actual_away = 1, 0
        elif match["home_goals"] < match["away_goals"]:
            actual_home, actual_away = 0, 1
        else:
            actual_home, actual_away = 0.5, 0.5

        new_home_rating = home_rating + K_FACTOR * (
            actual_home - expected_home
        )

        new_away_rating = away_rating + K_FACTOR * (
            actual_away - expected_away
        )

        ratings[home] = new_home_rating
        ratings[away] = new_away_rating

        results.append({
            "league_code": match["league_code"],
            "season": match["season"],
            "match_date": match["match_date"],
            "match_id": match["match_id"],
            "home_team": home,
            "away_team": away,
            "home_elo_before": round(home_rating, 2),
            "away_elo_before": round(away_rating, 2),
            "home_goals": int(match["home_goals"]),
            "away_goals": int(match["away_goals"]),
            "home_elo_after": round(new_home_rating, 2),
            "away_elo_after": round(new_away_rating, 2),
        })

    output = pd.DataFrame(results)

    output_dir = "data/processed"
    import os
    os.makedirs(output_dir, exist_ok=True)

    output.to_csv(
        f"{output_dir}/elo_match_history.csv",
        index=False
    )

    # Save Elo history to PostgreSQL
    elo_db = output[
        [
            "match_id",
            "home_elo_before",
            "away_elo_before",
            "home_elo_after",
            "away_elo_after",
        ]
    ].copy()

    with engine.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO elo_history (
                    match_id,
                    home_elo_before,
                    away_elo_before,
                    home_elo_after,
                    away_elo_after
                )
                VALUES (
                    :match_id,
                    :home_elo_before,
                    :away_elo_before,
                    :home_elo_after,
                    :away_elo_after
                )
                ON CONFLICT (match_id) DO UPDATE SET
                    home_elo_before = EXCLUDED.home_elo_before,
                    away_elo_before = EXCLUDED.away_elo_before,
                    home_elo_after = EXCLUDED.home_elo_after,
                    away_elo_after = EXCLUDED.away_elo_after
            """),
            elo_db.to_dict(orient="records"),
        )

    print("Elo history saved to PostgreSQL successfully!")


    final_ratings = pd.DataFrame([
        {"team": team, "elo_rating": round(rating, 2)}
        for team, rating in ratings.items()
    ]).sort_values("elo_rating", ascending=False)

    final_ratings.to_csv(
        f"{output_dir}/elo_current_ratings.csv",
        index=False
    )

    print(f"Matches processed: {len(output):,}")
    print(f"Teams rated: {len(final_ratings)}")
    print("\nTop 10 teams by final Elo rating:")
    print(final_ratings.head(10).to_string(index=False))
    print(f"\nSaved match history to {output_dir}/elo_match_history.csv")
    print(f"Saved final ratings to {output_dir}/elo_current_ratings.csv")


if __name__ == "__main__":
    calculate_elo()
