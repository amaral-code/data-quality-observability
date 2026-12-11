# Data quality and observability · NovaTech

[![CI](https://github.com/amaral-code/data-quality-observability/actions/workflows/ci.yml/badge.svg)](https://github.com/amaral-code/data-quality-observability/actions/workflows/ci.yml) [![Release](https://img.shields.io/github/v/release/amaral-code/data-quality-observability)](https://github.com/amaral-code/data-quality-observability/releases)

[Português](README.md)

This is project 24 of the series.

## Explain it in 1 minute

1. **Problem:** dbt (07) tests rows and Airflow (08) rejects empty tables. Nobody checked whether today's load arrived complete and as agreed.
2. **Decision:**
   - YAML data contracts with Soda Core 4 on DuckDB;
   - one contract per table, each with an owner;
   - one alert a day, with new and continuing failures kept apart.
3. **Engineering:**
   - November 2026 replayed day by day, with 13 planted incidents;
   - the volume threshold chosen from measured natural growth;
   - CI replays the 30 days and requires identical output.
4. **Proof:**
   - 11 of 11 in-scope incidents caught on the same day.
   - 0 false alarms in 17 clean days.
   - 83 of 83 generator duplicates found through the source lead.
5. **What went wrong:**
   - A unique-key rule found 0 of the 83 duplicates, because each copy gets a new key.
   - Two incidents planted to slip through did slip through.

Data contracts for the 3 tables behind NovaTech's revenue (opportunities, accounts, subscriptions). They run daily, alert on Slack or e-mail when something breaks, and keep a quality history.

**Problem.** Project 07 (dbt) tests rows and project 08 (Airflow) rejects empty tables. Nobody checked whether today's load arrived, arrived complete, matched what was agreed, or how it compared to last week.

**Solution.**
- **3 Soda Core 4 contracts** with 44 checks (schema, volume, freshness, keys, references, allowed values and ranges) on DuckDB.
- **Volume** never shrinks and grows at most 1% over the last approved count. **Freshness** requires the load to be under 2 hours old at the 6 a.m. check.
- **One alert a day,** with failures that persist from yesterday marked "continua".
- **An Airflow DAG** runs it after project 08's load.

**Result.** November 2026 replayed day by day, with 13 planted incidents:
- **11 of 11** in-scope incidents caught on the same day, and **0 false alarms** in 17 clean days.
- The 2 incidents planted to slip through did slip through (swapped MRR, yesterday's data with today's timestamp).
- On the generator's own dirty copy, the contract found **83 of 83 duplicate accounts through the source lead, and 0 through the key**.

**Volume threshold.** November's largest natural daily growth was 0.56%. A 1% threshold is the lowest candidate with 0 false alarms in 30 days (0.5% gives 1, 0.25% gives 4); the cost is that an extra load of up to 1% gets through.

**Limits.** The days are replayed, not lived; the incidents were chosen by the contracts' author; the DAG is only load-tested; no alert was actually sent. See the [runbook](docs/runbook.md).

## License

MIT
