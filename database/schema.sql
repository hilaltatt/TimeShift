PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS historical_events (
    event_id TEXT PRIMARY KEY,
    name_tr TEXT NOT NULL,
    name_en TEXT NOT NULL,
    year INTEGER NOT NULL,
    category TEXT NOT NULL,
    data_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS historical_sources (
    source_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL REFERENCES historical_events(event_id),
    title TEXT NOT NULL,
    start_year INTEGER,
    end_year INTEGER,
    text TEXT NOT NULL,
    url TEXT,
    source_type TEXT
);

CREATE TABLE IF NOT EXISTS simulations (
    simulation_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL REFERENCES historical_events(event_id),
    title TEXT,
    mode TEXT NOT NULL,
    model TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS simulation_nodes (
    node_id TEXT PRIMARY KEY,
    simulation_id TEXT NOT NULL REFERENCES simulations(simulation_id),
    parent_id TEXT REFERENCES simulation_nodes(node_id),
    depth INTEGER NOT NULL,
    historical_event_id TEXT NOT NULL,
    intervention TEXT,
    intervention_year INTEGER,
    validation_status TEXT NOT NULL,
    mode TEXT NOT NULL,
    node_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_decisions (
    decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
    simulation_id TEXT NOT NULL REFERENCES simulations(simulation_id),
    node_id TEXT NOT NULL REFERENCES simulation_nodes(node_id),
    parent_node_id TEXT,
    decision_text TEXT NOT NULL,
    decision_year INTEGER,
    source TEXT NOT NULL,          -- preset | suggested | free
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS timeline_events (
    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id TEXT NOT NULL REFERENCES simulation_nodes(node_id),
    event_key TEXT NOT NULL,
    year INTEGER NOT NULL,
    title TEXT NOT NULL,
    kind TEXT NOT NULL,             -- historical | hypothetical | intervention
    horizon TEXT,
    certainty TEXT,
    source_ids TEXT,
    UNIQUE(node_id, event_key)
);

CREATE TABLE IF NOT EXISTS causal_relations (
    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_id TEXT NOT NULL REFERENCES simulation_nodes(node_id),
    cause_key TEXT NOT NULL,
    effect_key TEXT NOT NULL,
    relation TEXT NOT NULL,
    origin TEXT NOT NULL,
    explanation TEXT
);

CREATE TABLE IF NOT EXISTS agent_executions (
    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    simulation_id TEXT,
    node_id TEXT,
    agent TEXT NOT NULL,
    round INTEGER,
    status TEXT NOT NULL,
    duration_s REAL,
    cached INTEGER,
    attempts INTEGER,
    input_tokens INTEGER,
    output_tokens INTEGER,
    error TEXT,
    mode TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS validation_results (
    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    node_id TEXT,
    round INTEGER,
    validator TEXT NOT NULL,        -- rule | critic
    passed INTEGER NOT NULL,
    n_errors INTEGER NOT NULL,
    n_warnings INTEGER NOT NULL,
    issues_json TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS api_usage (
    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent TEXT,
    model TEXT,
    status TEXT,
    input_tokens INTEGER,
    output_tokens INTEGER,
    attempt INTEGER,
    day TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluation_results (
    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment TEXT NOT NULL,       -- A | B | C | D
    scenario_id TEXT NOT NULL,
    mode TEXT NOT NULL,
    model TEXT,
    metrics_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(experiment, scenario_id, mode, model)
);

CREATE INDEX IF NOT EXISTS idx_nodes_sim ON simulation_nodes(simulation_id);
CREATE INDEX IF NOT EXISTS idx_exec_run ON agent_executions(run_id);
