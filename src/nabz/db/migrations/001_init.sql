-- Nabz initial schema (001_init.sql)

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_company (
    symbol TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    sector TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_price_daily (
    symbol TEXT NOT NULL,
    date TEXT NOT NULL,
    open REAL,
    high REAL,
    low REAL,
    close REAL NOT NULL,
    volume INTEGER,
    PRIMARY KEY (symbol, date),
    FOREIGN KEY (symbol) REFERENCES dim_company(symbol),
    CHECK (close >= 0),
    CHECK (open IS NULL OR open >= 0),
    CHECK (high IS NULL OR high >= 0),
    CHECK (low IS NULL OR low >= 0),
    CHECK (volume IS NULL OR volume >= 0)
);

CREATE TABLE IF NOT EXISTS fact_index_daily (
    index_name TEXT NOT NULL,
    date TEXT NOT NULL,
    close REAL NOT NULL,
    PRIMARY KEY (index_name, date),
    CHECK (close >= 0)
);

CREATE TABLE IF NOT EXISTS fact_financials_annual (
    symbol TEXT NOT NULL,
    fiscal_year INTEGER NOT NULL,
    revenue REAL,
    net_profit REAL,
    total_assets REAL,
    total_liabilities REAL,
    total_equity REAL,
    current_assets REAL,
    current_liabilities REAL,
    total_debt REAL,
    source TEXT,
    verified INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (symbol, fiscal_year),
    FOREIGN KEY (symbol) REFERENCES dim_company(symbol)
);

CREATE TABLE IF NOT EXISTS fact_snapshot (
    symbol TEXT NOT NULL,
    as_of TEXT NOT NULL,
    leverage_score REAL,
    liquidity_score REAL,
    profitability_score REAL,
    trend_score REAL,
    total_score REAL,
    band TEXT NOT NULL,
    methodology_version TEXT NOT NULL,
    PRIMARY KEY (symbol, as_of),
    FOREIGN KEY (symbol) REFERENCES dim_company(symbol)
);
