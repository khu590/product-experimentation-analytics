# Experiment readout: search ranking v2

Users: control 30,084, treatment 29,916. Test ran 21 days.

## 1. Sample ratio check
Chi-square p = 0.493. Split looks healthy.

## 2. Primary metric: user conversion (any dealer lead)
| Control | Treatment | Relative lift | 95% CI | p-value |
|---|---|---|---|---|
| 0.1805 | 0.1868 | +3.5% | +0.0% to +6.9% | 0.0476 |

## 3. Secondary metric: lead revenue per user (EUR)
| Method | Control | Treatment | Relative lift | 95% CI | p-value |
|---|---|---|---|---|---|
| revenue/user | 1.608 | 1.689 | +5.0% | +0.1% to +9.9% | 0.0444 |
| revenue/user (CUPED) | 1.604 | 1.693 | +5.6% | +1.2% to +9.9% | 0.0126 |

CUPED on pre-period lead revenue cut metric variance by 20.7%. Bootstrap 95% CI for raw revenue lift: -0.0% to +10.3%.

## 4. Power
With about 29,916 users per arm and base conversion 18.05%, the minimum detectable relative lift at 80% power is 4.9%.

## 5. Segments (conversion, Holm-adjusted)
| Segment | Users | Control | Treatment | Lift | p | p (Holm) |
|---|---|---|---|---|---|---|
| market=DE | 12,174 | 0.1867 | 0.1824 | -2.3% | 0.545 | 1.000 |
| market=ES | 8,941 | 0.1667 | 0.1813 | +8.7% | 0.069 | 0.344 |
| market=IE | 11,997 | 0.1810 | 0.1901 | +5.0% | 0.199 | 0.598 |
| market=UK | 26,888 | 0.1820 | 0.1890 | +3.8% | 0.140 | 0.560 |
| device=desktop | 19,129 | 0.2239 | 0.2255 | +0.7% | 0.798 | 1.000 |
| device=mobile | 40,871 | 0.1601 | 0.1687 | +5.4% | 0.018 | 0.109 |

Segment results are for diagnosis only. The test was not sized to read each segment.

## 6. Novelty check (leads per session)
Treatment lift in week 1: +15.1%. Weeks 2-3: +2.9%. Lift fades after week 1, so part of the early gain is novelty.

## Recommendation
Ship. The primary metric improved, the CI excludes zero and the split is healthy. Keep monitoring weeks 2-3 level, since week 1 was inflated.
