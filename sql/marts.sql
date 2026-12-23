-- Exact prior-day timestamp join prevents leakage and handles missing hours.
CREATE VIEW hourly_scored AS
SELECT h.*, p.demand_mw AS naive_mw,
 CASE WHEN h.demand_mw IS NOT NULL AND h.forecast_mw IS NOT NULL THEN abs(h.forecast_mw-h.demand_mw) END AS abs_error,
 CASE WHEN h.demand_mw IS NOT NULL AND h.forecast_mw IS NOT NULL AND p.demand_mw IS NOT NULL THEN abs(h.forecast_mw-h.demand_mw) END AS matched_error,
 CASE WHEN h.demand_mw IS NOT NULL AND h.forecast_mw IS NOT NULL AND p.demand_mw IS NOT NULL THEN abs(p.demand_mw-h.demand_mw) END AS naive_error,
 CASE WHEN h.demand_mw IS NOT NULL AND h.forecast_mw IS NOT NULL AND p.demand_mw IS NOT NULL THEN h.demand_mw END AS matched_demand
FROM fact_hourly h LEFT JOIN fact_hourly p ON p.ba=h.ba AND p.hour_utc=strftime('%Y-%m-%dT%H:%M:%S',h.hour_utc,'-1 day');
CREATE TABLE mart_daily AS
SELECT ba,substr(hour_utc,1,10) AS day,count(*) AS observed_hours,
 count(demand_mw) AS demand_hours,count(abs_error) AS scored_hours,count(matched_error) AS matched_hours,
 round(sum(demand_mw),1) AS demand_mwh,round(max(demand_mw),1) AS peak_mw,
 round(sum(generation_mw),1) AS generation_mwh,
 round(sum(CASE WHEN abs_error IS NOT NULL THEN demand_mw END),1) AS scored_demand,
 round(sum(abs_error),1) AS error_mwh,
 round(sum(matched_demand),1) AS matched_demand,round(sum(matched_error),1) AS matched_error,
 round(sum(naive_error),1) AS naive_error,
 sum(CASE WHEN abs_error IS NOT NULL AND abs_error>=500 AND abs_error/demand_mw>=0.10 THEN 1 ELSE 0 END) AS large_error_hours,
 round(sum(coal_mw),1) AS coal_mwh,round(sum(gas_mw),1) AS gas_mwh,round(sum(nuclear_mw),1) AS nuclear_mwh,
 round(sum(hydro_mw),1) AS hydro_mwh,round(sum(solar_mw),1) AS solar_mwh,
 round(sum(wind_mw),1) AS wind_mwh,round(sum(geothermal_mw),1) AS geothermal_mwh,
 round(sum(interchange_mw),1) AS interchange_mwh
FROM hourly_scored GROUP BY ba,substr(hour_utc,1,10);
CREATE UNIQUE INDEX mart_daily_key ON mart_daily(ba,day);
