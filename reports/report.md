# Reproducibility report: Weather vs. Flights – Winter Storm Elliott

**44 of 45 numbers match** the original analysis (1 differs).

| Slide | Number | Original | Re-run | Status |
|---|---|---|---|---|
| 5 | Cancellation rate, normal days (%) | 0.7 | 0.7 | ✅ match |
| 5 | Cancellation rate, storm (%) | 25.0 | 25.0 | ✅ match |
| 5 | Cancellation rate, aftermath (%) | 15.2 | 15.2 | ✅ match |
| 5 | Storm vs. normal (times) | 36 | 36.1 | ✅ match |
| 5 | Avg. departure delay, normal (min) | 13 | 13.3 | ✅ match |
| 5 | Avg. departure delay, storm (min) | 62 | 62.4 | ✅ match |
| 5 | Cancelled departures, storm | 3201 | 3201 | ✅ match |
| 6 | Storm cancellation rate BUF (%) | 59.0 | 59.0 | ✅ match |
| 6 | Storm cancellation rate MDW (%) | 49.7 | 49.7 | ✅ match |
| 6 | Storm cancellation rate DEN (%) | 28.8 | 28.8 | ✅ match |
| 6 | Storm cancellation rate ORD (%) | 16.1 | 16.1 | ✅ match |
| 6 | Storm cancellation rate PHX (%) | 15.7 | 15.7 | ✅ match |
| 6 | Storm cancellations coded 'weather' (%) | 58 | 57.8 | ✅ match |
| 2 | Days with 100 % cancellations at BUF | Dec 24–26 | Dec 24–27 | ⚠️ differs |
| 7 | Biggest 24 h temperature drop DEN (°C) | -35.0 | -35.0 | ✅ match |
| 7 | Biggest 24 h temperature drop ORD (°C) | -22.8 | -22.8 | ✅ match |
| 7 | Biggest 24 h temperature drop MDW (°C) | -23.4 | -23.4 | ✅ match |
| 7 | Biggest 24 h temperature drop BUF (°C) | -19.0 | -19.0 | ✅ match |
| 7 | Biggest 24 h temperature drop PHX (°C) | -8.9 | -8.9 | ✅ match |
| 8 | BUF snow hours per day, storm | 15 | 14.7 | ✅ match |
| 8 | BUF max wind speed (km/h) | 72 | 72.4 | ✅ match |
| 8 | BUF lowest pressure (hPa) | 982 | 981.8 | ✅ match |
| 9 | Snow hours vs. % cancelled (Spearman) | 0.35 | 0.35 | ✅ match |
| 9 | Snow hours vs. % cancelled (Pearson) | 0.5 | 0.5 | ✅ match |
| 9 | Min. temperature vs. % cancelled (Spearman) | -0.27 | -0.27 | ✅ match |
| 9 | Min. temperature vs. % cancelled (Pearson) | -0.37 | -0.37 | ✅ match |
| 9 | Max. wind vs. % cancelled (Spearman) | 0.26 | 0.26 | ✅ match |
| 9 | Max. wind vs. % cancelled (Pearson) | 0.37 | 0.37 | ✅ match |
| 9 | Precipitation vs. % cancelled (Spearman) | 0.15 | 0.15 | ✅ match |
| 9 | Min. temperature vs. avg. departure delay (shown without method) | -0.58 | -0.58 | ✅ match |
| 10 | Weather share of cancellations BUF (%) | 87 | 87.3 | ✅ match |
| 10 | Weather share of cancellations ORD (%) | 71 | 70.8 | ✅ match |
| 10 | Weather share of cancellations DEN (%) | 46 | 46.1 | ✅ match |
| 10 | Weather share of cancellations MDW (%) | 32 | 31.7 | ✅ match |
| 10 | Weather share of cancellations PHX (%) | 19 | 18.6 | ✅ match |
| 11 | Southwest peak daily cancellation rate (%) | 78 | 77.7 | ✅ match |
| 11 | Southwest peak day | 2022-12-26 | 2022-12-26 | ✅ match |
| 11 | Southwest aftermath cancellations coded 'airline' (%) | 98 | 98.4 | ✅ match |
| 11 | Other airlines' aftermath cancellations coded 'airline' (%) | 18 | 18.3 | ✅ match |
| 11 | Southwest share of all flights (%) | 30 | 30.3 | ✅ match |
| 12 | PHX Southwest cancellation rate, storm (%) | 32.5 | 32.5 | ✅ match |
| 12 | PHX Southwest cancellation rate, aftermath (%) | 40.4 | 40.4 | ✅ match |
| 12 | PHX other airlines' cancellation rate, storm (%) | 6.3 | 6.3 | ✅ match |
| 12 | PHX other airlines' cancellation rate, aftermath (%) | 0.9 | 0.9 | ✅ match |
| 12 | PHX max daily wind, whole month (km/h, slide says 'under 14') | 14 | 13.8 | ✅ match |

## Notes

- **Cold vs. delays:** Pearson = -0.58, Spearman = -0.36. The slide shows the Pearson value without naming the method; the heatmap on the same slide shows Spearman.
- **Buffalo closure:** 100 % of BUF departures were cancelled on Dec 24–27 (local flight dates).
- **PHX wind:** highest daily average = 13.8 km/h, highest single hour = 33.5 km/h.
- **Chi-square (storm airports, normal vs. storm):** chi² = 9073.2, p = 0.0e+00.
- **Delays** are averaged over flights that actually flew. 76 cancelled flights still carry a dep_delay value in the data and are left out.

## Charts

![Cancellations per day](figures/cancellations_per_day.png)

![Southwest vs. others](figures/southwest_vs_others.png)

![Snow vs. cancellations](figures/snow_vs_cancellations.png)
