import json
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text, URL


# Project paths
PROJECT_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_DIR / "data" / "raw"

# Load database credentials
load_dotenv(PROJECT_DIR / ".env")

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME", "bundesliga_db"),
)

engine = create_engine(DATABASE_URL)

LEAGUE_NAMES = {
    "bl1": "Bundesliga 1",
    "bl2": "Bundesliga 2",
}


def insert_returning_id(connection, query, params):
    result = connection.execute(text(query), params)
    return result.scalar_one()


def get_result(match):
    """Return the final score when available."""
    results = match.get("matchResults") or []

    if not results:
        return None, None

    # Prefer the final result over halftime or intermediate results.
    final_results = [
        result for result in results
        if result.get("resultName") == "Endergebnis"
    ]

    selected = final_results[-1] if final_results else results[-1]

    return (
        selected.get("pointsTeam1"),
        selected.get("pointsTeam2"),
    )


def get_venue_id(connection, location, venue_cache):
    if not location:
        return None

    venue_name = location.get("locationStadium")
    city = location.get("locationCity")

    if not venue_name and not city:
        return None

    key = (venue_name, city)

    if key in venue_cache:
        return venue_cache[key]

    # Match NULL values correctly so reruns do not create duplicates.
    venue_id = connection.execute(
        text("""
            SELECT venue_id
            FROM dim_venue
            WHERE venue_name IS NOT DISTINCT FROM :venue_name
              AND city IS NOT DISTINCT FROM :city
            LIMIT 1
        """),
        {"venue_name": venue_name, "city": city},
    ).scalar_one_or_none()

    if venue_id is None:
        venue_id = insert_returning_id(
            connection,
            """
            INSERT INTO dim_venue (venue_name, city)
            VALUES (:venue_name, :city)
            RETURNING venue_id
            """,
            {"venue_name": venue_name, "city": city},
        )

    venue_cache[key] = venue_id
    return venue_id


def load_matches():
    loaded_matches = 0
    skipped_files = 0
    errors = []
    team_cache = {}
    venue_cache = {}

    with engine.begin() as connection:
        # Register leagues.
        league_ids = {}

        for code, name in LEAGUE_NAMES.items():
            league_ids[code] = insert_returning_id(
                connection,
                """
                INSERT INTO dim_league (league_code, league_name)
                VALUES (:code, :name)
                ON CONFLICT (league_code)
                DO UPDATE SET league_name = EXCLUDED.league_name
                RETURNING league_id
                """,
                {"code": code, "name": name},
            )

        # Process each league and season.
        for league_code in LEAGUE_NAMES:
            for season in range(2010, 2026):
                file_path = RAW_DIR / f"{league_code}_{season}.json"

                if not file_path.exists():
                    print(f"Missing file: {file_path.name}")
                    skipped_files += 1
                    continue

                try:
                    with file_path.open("r", encoding="utf-8") as file:
                        matches = json.load(file)
                except (OSError, json.JSONDecodeError) as error:
                    errors.append(f"{file_path.name}: {error}")
                    continue

                for match in matches:
                    try:
                        match_id = match.get("matchID")

                        if match_id is None:
                            raise ValueError("Missing match ID")

                        home = match.get("team1") or {}
                        away = match.get("team2") or {}

                        home_name = home.get("teamName")
                        away_name = away.get("teamName")

                        if not home_name or not away_name:
                            raise ValueError("Missing team name")

                        home_key = home_name.strip()
                        away_key = away_name.strip()

                        for team_key, team_name in [
                            (home_key, home_name),
                            (away_key, away_name),
                        ]:
                            if team_key not in team_cache:
                                team_cache[team_key] = insert_returning_id(
                                    connection,
                                    """
                                    INSERT INTO dim_team (team_name)
                                    VALUES (:team_name)
                                    ON CONFLICT (team_name)
                                    DO UPDATE SET team_name = EXCLUDED.team_name
                                    RETURNING team_id
                                    """,
                                    {"team_name": team_name.strip()},
                                )

                        home_goals, away_goals = get_result(match)

                        location = match.get("location")
                        venue_id = get_venue_id(
                            connection, location, venue_cache
                        )

                        group = match.get("group") or {}
                        match_date = match.get("matchDateTime")

                        connection.execute(
                            text("""
                                INSERT INTO fact_match (
                                    match_id,
                                    league_id,
                                    season,
                                    match_date,
                                    home_team_id,
                                    away_team_id,
                                    home_goals,
                                    away_goals,
                                    matchday,
                                    status,
                                    venue_id
                                )
                                VALUES (
                                    :match_id,
                                    :league_id,
                                    :season,
                                    :match_date,
                                    :home_team_id,
                                    :away_team_id,
                                    :home_goals,
                                    :away_goals,
                                    :matchday,
                                    :status,
                                    :venue_id
                                )
                                ON CONFLICT (match_id)
                                DO UPDATE SET
                                    league_id = EXCLUDED.league_id,
                                    season = EXCLUDED.season,
                                    match_date = EXCLUDED.match_date,
                                    home_team_id = EXCLUDED.home_team_id,
                                    away_team_id = EXCLUDED.away_team_id,
                                    home_goals = EXCLUDED.home_goals,
                                    away_goals = EXCLUDED.away_goals,
                                    matchday = EXCLUDED.matchday,
                                    status = EXCLUDED.status,
                                    venue_id = EXCLUDED.venue_id
                            """),
                            {
                                "match_id": match_id,
                                "league_id": league_ids[league_code],
                                "season": season,
                                "match_date": match_date,
                                "home_team_id": team_cache[home_key],
                                "away_team_id": team_cache[away_key],
                                "home_goals": home_goals,
                                "away_goals": away_goals,
                                "matchday": group.get("groupOrderID"),
                                "status": (
                                    "finished"
                                    if match.get("matchIsFinished")
                                    else "scheduled"
                                ),
                                "venue_id": venue_id,
                            },
                        )

                        loaded_matches += 1

                    except Exception as error:
                        errors.append(
                            f"{league_code} {season}, "
                            f"match {match.get('matchID')}: {error}"
                        )

                print(
                    f"Processed {league_code} {season}/{season + 1}: "
                    f"{len(matches)} source records"
                )

    print("\n--- DATABASE LOAD SUMMARY ---")
    print("Match records processed:", loaded_matches)
    print("Files skipped:", skipped_files)
    print("Errors:", len(errors))

    for error in errors[:10]:
        print("ERROR:", error)

    if len(errors) > 10:
        print(f"...and {len(errors) - 10} more errors")


if __name__ == "__main__":
    load_matches()