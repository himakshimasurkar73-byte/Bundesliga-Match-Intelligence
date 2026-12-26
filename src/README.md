# Bundesliga Match Intelligence ⚽

## 1. Project Overview

Bundesliga Match Intelligence is a football analytics project developed using Python, PostgreSQL, and Streamlit.

The project analyses historical Bundesliga 1 and Bundesliga 2 match data, calculates team Elo ratings, displays league standings, estimates match outcomes, and identifies teams in the historical relegation zone.

The project combines database management, data processing, statistical analysis, and interactive visualization in a single dashboard.

## 2. Project Objectives

- Analyse historical Bundesliga match results.
- Store and query football data using PostgreSQL.
- Calculate team strength ratings using the Elo rating system.
- Display season-wise league standings.
- Estimate possible match outcomes using Elo ratings.
- Analyse historical relegation positions.
- Present football statistics through an interactive dashboard.
- Check selected database data-quality conditions.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data processing and calculations |
| PostgreSQL | Relational database management |
| SQL | Data retrieval and analytical queries |
| Pandas | Data manipulation |
| Streamlit | Interactive dashboard |
| Plotly | Charts and visualizations |
| SQLAlchemy | Database connectivity |
| Git | Version control |

## 4. Main Features

### Overview
Displays key project statistics, including the number of matches, teams, leagues, and Elo records.

### Season Standings
Calculates standings from historical match results using wins, draws, losses, goals scored, goal difference, and points.

### Team Elo Ratings
Displays team ratings calculated using the Elo rating system and compares team strengths.

### Match Predictor
Estimates home-win, draw, and away-win probabilities using team Elo ratings and a home-advantage adjustment.

These estimates are preliminary and have not been validated as calibrated predictions.

### Relegation Analysis
Identifies the bottom three teams in a selected Bundesliga 1 season based on the available match results.

The analysis distinguishes the bottom two positions from the third-bottom position, which is labelled as playoff or relegation risk.

This is a historical standings analysis, not a future relegation prediction.

### Data Health
Checks selected database conditions, including match availability, missing scores, missing team IDs, and Elo-history records.

## 5. Dataset

The project contains historical match data for Bundesliga 1 and Bundesliga 2 across seasons from 2010 to 2025.

Current recorded dataset statistics:

- Total match records: 9,792
- Leagues: 2
- Teams: 54

The dataset was processed and loaded into PostgreSQL for analysis.

## 6. Project Structure

```text
Bundesliga_Match_Intelligence/
│
├── app/
│   └── app.py
│
├── data/
│   ├── raw/
│   └── processed/
│
├── src/
│   ├── extract/
│   ├── transform/
│   ├── load/
│   ├── quality/
│   ├── pipeline.py
│   ├── elo_ratings.py
│   ├── match_predictor.py
│   └── relegation_simulation.py
│
├── sql/
│   ├── 02_indexes.sql
│   ├── 03_analysis_queries.sql
│   └── 04_relegation_analysis.sql
│
├── tests/
├── .env
├── .gitignore
└── README.md
```

The `relegation_simulation.py` file is reserved for future development; a completed relegation probability simulator is not currently included in the project features.

## 7. Database

The project uses PostgreSQL to store and query football data.

The main database tables include:

- `dim_league`
- `dim_team`
- `dim_venue`
- `fact_match`
- `elo_history`

Additional tables support data validation and other analytical operations.

Database credentials are stored in a local `.env` file and should not be published publicly.

## 8. Installation and Execution

### Prerequisites

- Python 3
- PostgreSQL
- Git (optional)

### Step 1: Create and activate a virtual environment

On Windows PowerShell:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:

```cmd
.venv\Scripts\activate.bat
```

### Step 2: Install dependencies

If a `requirements.txt` file exists:

```powershell
pip install -r requirements.txt
```

Otherwise, install the required packages:

```powershell
pip install pandas sqlalchemy psycopg2-binary python-dotenv streamlit plotly requests numpy
```

### Step 3: Configure the database

Create and configure the PostgreSQL database using the project's SQL schema and local environment settings.

Ensure the `.env` file contains the correct database connection settings expected by `src/pipeline.py`.

Do not upload database passwords or other credentials to GitHub.

### Step 4: Run the dashboard

From the project root directory:

```powershell
python -m streamlit run app/app.py
```

Open the local address displayed in the terminal.

## 9. Limitations

- Match outcome probabilities are preliminary Elo-based estimates.
- Historical relegation analysis does not calculate future relegation probabilities.
- Data-quality checks cover selected conditions rather than every possible issue.
- Standings are calculated from the available match results; tie-break rules may differ from official historical regulations.
- The project requires a correctly configured PostgreSQL database.

## 10. Future Enhancements

- Implement a relegation probability simulation.
- Validate and calibrate match outcome probabilities.
- Add automated tests for data processing and analytical queries.
- Improve data-quality reporting.
- Add additional interactive football analytics.
- Deploy the dashboard for public access.

## 11. Conclusion

Bundesliga Match Intelligence demonstrates how Python, SQL, PostgreSQL, and Streamlit can be integrated to analyse football data.

The project provides an interactive environment for exploring historical standings, team strength ratings, estimated match outcomes, and relegation-zone analysis.