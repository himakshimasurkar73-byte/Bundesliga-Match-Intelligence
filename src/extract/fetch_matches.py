import json
import time
from pathlib import Path

import requests


BASE_URL = "https://api.openligadb.de/getmatchdata"
LEAGUES = ["bl1", "bl2"]
SEASONS = range(2010, 2026)

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)


def fetch_season(league: str, season: int) -> list:
    """Fetch one league season from OpenLigaDB."""
    url = f"{BASE_URL}/{league}/{season}"

    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        matches = response.json()

        if not isinstance(matches, list):
            raise ValueError("Unexpected API response format.")

        output_file = RAW_DIR / f"{league}_{season}.json"

        with output_file.open("w", encoding="utf-8") as file:
            json.dump(matches, file, ensure_ascii=False, indent=2)

        print(f"Saved {league} {season}/{season + 1}: {len(matches)} matches")
        return matches

    except (requests.RequestException, ValueError) as error:
        print(f"Failed {league} {season}/{season + 1}: {error}")
        return []


def main():
    total_matches = 0
    successful_requests = 0
    failed_requests = 0

    for league in LEAGUES:
        for season in SEASONS:
            matches = fetch_season(league, season)

            if matches:
                successful_requests += 1
                total_matches += len(matches)
            else:
                failed_requests += 1

            # Be respectful to the API.
            time.sleep(1)

    print("\n--- EXTRACTION SUMMARY ---")
    print("Successful requests:", successful_requests)
    print("Empty or failed responses:", failed_requests)
    print("Total matches collected:", total_matches)
    print("Raw data folder:", RAW_DIR)


if __name__ == "__main__":
    main()