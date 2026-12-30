# Product Experimentation Analytics

An A/B test of a new search ranking on a used-car marketplace, from raw event data to a ship or no-ship decision. Data is modelled in dbt on DuckDB, tested, and analysed in Python.

## The question

Does search ranking v2 get more users to contact a dealer, and does it earn more lead revenue per user?

## What it does

| Step | File | Concepts |
|---|---|---|
| Synthetic data | `src/generate_data.py` | 60,000 users, about 240,000 sessions, hash-based 50/50 assignment, a stable user intent, a novelty bump in week 1, no effect in one market |
| dbt staging | `dbt/models/staging/` | typed views over raw CSVs; unique, not null, accepted values and relationship tests |
| dbt marts | `dbt/models/marts/` | user-level experiment table (outcomes counted only after first exposure), daily metrics by variant, a custom generic test and a singular test |
| Analysis | `src/ab_analysis.py` | sample ratio mismatch check, two-proportion z-test, Welch t-test, CUPED, bootstrap CI, minimum detectable effect, Holm correction on segments, novelty check |
| Readout | `reports/experiment_readout.md` | one-page result with a recommendation |
| Tests and CI | `tests/`, `.github/workflows/ci.yml` | unit tests for every statistic; the full pipeline runs on each push |

## Run it

```bash
pip install -r requirements.txt
bash run_all.sh
```

## Result (seed 42)

- Split is healthy: SRM p = 0.49.
- User conversion rose from 18.05% to 18.68%, a 3.5% relative lift (p = 0.048).
- CUPED with pre-period lead revenue cut variance by about 21%. Revenue per user lift is 5.6% with a 95% CI of 1.2% to 9.9%.
- Week 1 lift was 15%, weeks 2 and 3 only 3%. Part of the early gain is novelty, so the long-run effect is smaller than the headline.
- No segment is significant after Holm correction. Germany shows no gain, which matches how the data was built.

## Key formulas

- Two-proportion z = (p_t - p_c) / sqrt(p(1 - p)(1/n_c + 1/n_t)), p pooled
- CUPED: y_adj = y - theta (x - mean(x)), theta = cov(y, x) / var(x)
- MDE (absolute) = (z_alpha/2 + z_power) x sqrt(2 p (1 - p) / n)
- SRM: chi-square goodness of fit against the planned split

## Why these checks matter

An A/B result is only as good as the assignment. The SRM check runs first because a broken split makes every later number wrong. Outcomes are counted only after a user's first exposure, so earlier behaviour cannot leak in. Segments are reported with a multiple-testing correction because slicing six ways will find a "winner" by chance.

Data is synthetic and generated with a fixed seed.
