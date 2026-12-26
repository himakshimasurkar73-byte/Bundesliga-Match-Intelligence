CREATE TABLE IF NOT EXISTS dim_league (
    league_id SERIAL PRIMARY KEY,
    league_code VARCHAR(10) UNIQUE NOT NULL,
    league_name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_team (
    team_id SERIAL PRIMARY KEY,
    team_name VARCHAR(150) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_venue (
    venue_id SERIAL PRIMARY KEY,
    venue_name VARCHAR(200),
    city VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS fact_match (
    match_id BIGINT PRIMARY KEY,
    league_id INTEGER REFERENCES dim_league(league_id),
    season INTEGER NOT NULL,
    match_date TIMESTAMP,
    home_team_id INTEGER REFERENCES dim_team(team_id),
    away_team_id INTEGER REFERENCES dim_team(team_id),
    home_goals INTEGER,
    away_goals INTEGER,
    matchday INTEGER,
    status VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS etl_run_log (
    run_id SERIAL PRIMARY KEY,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    finished_at TIMESTAMP,
    status VARCHAR(30),
    message TEXT
);

CREATE TABLE IF NOT EXISTS dq_results (
    dq_id SERIAL PRIMARY KEY,
    check_name VARCHAR(150) NOT NULL,
    passed BOOLEAN NOT NULL,
    details TEXT,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS fact_goal (
    goal_id BIGSERIAL PRIMARY KEY,
    match_id BIGINT REFERENCES fact_match(match_id),
    team_id INTEGER REFERENCES dim_team(team_id),
    minute INTEGER,
    player_name VARCHAR(150),
    goal_type VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS table_validation (
    validation_id BIGSERIAL PRIMARY KEY,
    league_id INTEGER REFERENCES dim_league(league_id),
    season INTEGER NOT NULL,
    team_id INTEGER REFERENCES dim_team(team_id),
    calculated_position INTEGER,
    official_position INTEGER,
    calculated_points INTEGER,
    official_points INTEGER,
    validated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sim_results (
    simulation_id BIGSERIAL PRIMARY KEY,
    league_id INTEGER REFERENCES dim_league(league_id),
    season INTEGER NOT NULL,
    team_id INTEGER REFERENCES dim_team(team_id),
    title_probability NUMERIC(7,4),
    top_four_probability NUMERIC(7,4),
    relegation_probability NUMERIC(7,4),
    simulated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE fact_match
ADD COLUMN IF NOT EXISTS venue_id INTEGER
REFERENCES dim_venue(venue_id);
 Elo rating history for each match
CREATE TABLE IF NOT EXISTS elo_history (
    elo_id BIGSERIAL PRIMARY KEY,
    match_id BIGINT NOT NULL REFERENCES fact_match(match_id),
    home_elo_before NUMERIC(10,2),
    away_elo_before NUMERIC(10,2),
    home_elo_after NUMERIC(10,2),
    away_elo_after NUMERIC(10,2),
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (match_id)
);

CREATE INDEX IF NOT EXISTS idx_elo_history_match
ON elo_history(match_id);