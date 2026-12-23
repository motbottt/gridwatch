# Methodology and data dictionary

## Source and date boundary
The six-month EIA-930 balance file is organized on reporting days in each balancing authority's local zone. GridWatch uses the supplied UTC hour-ending timestamp rather than assuming local zones or daylight savings rules. Jan 2 through Jun 30, 2026 is chosen to avoid partial UTC boundary days. Source data may be revised; the exact downloaded file's SHA-256 and range are recorded in snapshot metadata and the warehouse manifest.

## Grain and quality
- Primary key: (ba, hour_utc). UTC timestamps are ISO 8601 strings with explicit UTC semantics.
- Demand and net generation use EIA adjusted series. Raw demand remains in a separate field.
- A nonfinite or blank numeric value becomes NULL. Demand and forecasts outside (0, 500,000] MW are null for analytics; this is an explicit coarse plausibility screen, not a validated physical capacity rule. Zero/negative signed generation values remain valid net output.
- Quality flags: bit 1 invalid adjusted demand; bit 2 invalid forecast; bit 4 raw demand differs from usable adjusted demand.
- Solar and wind include both integrated and non-integrated battery categories where reported; blanks are not silently treated as zero. When one subtype is reported, its sum is the known subtotal.
- Generation-only balancing authorities may have missing demand, and this is expected. No national aggregate is constructed by blindly summing across overlapping service areas.
- Daily aggregations use available reported hours; demand and forecast completeness counts are included. Incomplete daily totals are not imputed.

## Metrics
| Field | Definition |
|---|---|
| demand_mwh | Sum of hourly adjusted average demand MW across included hours, interpreted as MWh for one-hour intervals |
| peak_mw | Maximum adjusted hourly demand |
| generation_mwh | Sum of adjusted net generation over observed hours |
| scored_hours | Count of hours with both valid actual demand and reported forecast |
| scored_demand | Sum of actual demand on scored hours |
| error_mwh | Sum of absolute forecast errors on scored hours |
| WAPE | 100 × sum(error_mwh) / sum(scored_demand); never average daily percentages |
| matched_hours | Count of valid actual, reported forecast, and exact 24-hour-lag demand |
| matched_error / naive_error | Absolute error sums on the same matched comparison hours |
| matched_demand | Actual demand sum over the common matched comparison hours |
| large_error_hours | Count of scored hours with absolute error ≥500 MW and relative error ≥10% |
| fuel_mwh | Sum of reported net generation for selected fuel category. All-missing category stays NULL. |
| renewable share | Sum of reported wind, solar, hydro excluding pumped storage, geothermal / reported net generation. Not full consumption mix; not capped. |
| interchange_mwh | EIA's adjusted interchange convention; signed value is retained, not used as a consumption measure. |

Baseline uses the previous UTC day's exact hour and is calculated on common matched hours. This is a simple historical benchmark, not a trained forecast or a causal model. Large-error flags are not evidence of physical grid outages. The comparison does not control for weather or changes in reporting practices.

## Data freshness
The embedded JSON is a historical extract whose metadata includes retrieval time and source checksum. The refresh workflow is manual and emits a new snapshot artifact for review. No API tokens, user data, or secrets are stored.
