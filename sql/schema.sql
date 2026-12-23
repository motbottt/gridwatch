PRAGMA journal_mode=DELETE;
CREATE TABLE fact_hourly (
 ba TEXT NOT NULL, region TEXT NOT NULL, hour_utc TEXT NOT NULL,
 raw_demand_mw REAL, demand_mw REAL CHECK(demand_mw>0), forecast_mw REAL CHECK(forecast_mw>0),
 generation_mw REAL, interchange_mw REAL, coal_mw REAL, gas_mw REAL, nuclear_mw REAL,
 hydro_mw REAL, solar_mw REAL, wind_mw REAL, geothermal_mw REAL, flags INTEGER NOT NULL,
 PRIMARY KEY(ba,hour_utc)
) WITHOUT ROWID;
CREATE INDEX fact_region_hour_idx ON fact_hourly(region,hour_utc);
CREATE TABLE ingest_manifest(source TEXT, sha256 TEXT PRIMARY KEY, row_count INTEGER, first_utc TEXT,last_utc TEXT);
