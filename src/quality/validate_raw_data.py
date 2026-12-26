import json
from pathlib import Path

import pandas as pd


RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"


def validate_data():
    records = []
    missing_files = []
    errors = []

    for league in ["bl1", "bl2"]:
        for season in range(2010, 2026):
            file_path = RAW_DIR / f"{league}_{season}.json"

            if not file_path.exists():
                missing_files.append(file_path.name)
                continue

            try:
                with file_path.open("r", encoding="utf-8") as file:
                    matches = json.load(file)

                if not isinstance(matches, list):
                    errors.append(f"{file_path.name}: response is not a list")
                    continue

                for match in matches:
                    team1 = match.get("team1") or {}
                    team2 = match.get("team2") or {}

                    records.append({
                        "league": league,
                        "requested_season": season,
                        "match_id": match.get("matchID"),
                        "date": match.get("matchDateTime"),
                        "home_team": team1.get("teamName"),
                        "away_team": team2.get("teamName"),
                    })

            except (json.JSONDecodeError, OSError) as error:
                errors.append(f"{file_path.name}: {error}")

    df = pd.DataFrame(records)

    print("\n--- RAW DATA VALIDATION ---")
    print("Files expected:", 32)
    print("Missing files:", missing_files or "None")
    print("Total match records:", len(df))

    if df.empty:
        print("No records found. Check the extraction files.")
        return

    print("Missing match IDs:", df["match_id"].isna().sum())
    print("Duplicate match IDs:", df["match_id"].duplicated().sum())
    print("Missing home team names:", df["home_team"].isna().sum())
    print("Missing away team names:", df["away_team"].isna().sum())

    print("\nRecords by league:")
    print(df.groupby("league").size().to_string())

    print("\nRecords by requested season:")
    print(df.groupby(["league", "requested_season"]).size().to_string())

    print("\nUnique teams by league:")
    for league, group in df.groupby("league"):
        teams = set(group["home_team"].dropna())
        teams.update(group["away_team"].dropna())
        print(f"{league}: {len(teams)} unique teams")

    print("\nDate range by league:")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    for league, group in df.groupby("league"):
        dates = group["date"].dropna()
        if not dates.empty:
            print(
                f"{league}: "
                f"{dates.min().date()} to {dates.max().date()}"
            )

    print("\nValidation errors:", errors or "None")

    if missing_files or errors:
        print("\nWARNING: Resolve missing files or parsing errors.")
    elif (
        df["match_id"].isna().any()
        or df["match_id"].duplicated().any()
        or df["home_team"].isna().any()
        or df["away_team"].isna().any()
    ):
        print("\nWARNING: Some match records need investigation.")
    else:
        print("\nBasic checks passed. Review league and season counts above.")


if __name__ == "__main__":
    validate_data()
