CREATE INDEX IF NOT EXISTS idx_match_season
ON fact_match (season);

CREATE INDEX IF NOT EXISTS idx_match_league_season
ON fact_match (league_id, season);

CREATE INDEX IF NOT EXISTS idx_match_home_team
ON fact_match (home_team_id);

CREATE INDEX IF NOT EXISTS idx_match_away_team
ON fact_match (away_team_id);

CREATE INDEX IF NOT EXISTS idx_match_date
ON fact_match (match_date);

CREATE INDEX IF NOT EXISTS idx_goal_match
ON fact_goal (match_id);

CREATE INDEX IF NOT EXISTS idx_validation_season
ON table_validation (league_id, season);

CREATE INDEX IF NOT EXISTS idx_simulation_season
ON sim_results (league_id, season);