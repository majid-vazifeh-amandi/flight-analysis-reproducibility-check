# Flight analysis – reproducibility check

**Does a data analysis still hold up when you re-run it from scratch?**

I took a real analysis – how **Winter Storm Elliott** (Dec 21–26, 2022) disrupted flights at five
US airports – and built an automated pipeline that **re-computes all 45 numbers** from its
presentation with one independent script, checks each one against the original, and reports
every difference. It runs on every push via GitHub Actions.

Built with **Claude** (Anthropic) as an AI pair programmer.

## Result

**44 of 45 numbers reproduce.** Full table: [`reports/report.md`](reports/report.md)

| | Finding |
|---|---|
| ⚠️ One real error | The original says Buffalo cancelled 100 % of departures on **Dec 24–26**; the data shows **Dec 24–27**. |
| ℹ️ One missing label | “Cold vs. delays: −0.58” is a **Pearson** correlation, shown next to a **Spearman** heatmap (−0.36). Both are correct, but the method isn’t named. |
| ℹ️ One method choice made explicit | Average delays only count flights that actually flew: 76 cancelled flights still carry a delay value in the data. |

## How it works

```
data/prep_flights.csv ──────┐
                            ├─► src/rerun.py ─► reports/results.json   (all re-computed values)
data/prep_weather_hourly.csv┘        │          reports/report.md      (original vs. re-run)
                                     │          reports/figures/*.png
original_numbers.json ───────────────┘
(every number from the original presentation, with slide number and rounding tolerance)
```

- **Data:** two cleaned tables (67,198 departures, 3,720 hourly weather records for 5 airports × 744 hours),
  exported as CSV from the PostgreSQL / dbt pipeline of the original analysis.
- **`src/rerun.py`:** recomputes all four hypotheses from the CSV files only – pandas and matplotlib, no database.
- **`original_numbers.json`:** the 45 values from the original slides, each with a tolerance for rounding.
- **GitHub Action** (`.github/workflows/rerun.yml`): runs the check on every push, shows the comparison
  table on the run page and attaches the report and charts as an artifact.

## The four hypotheses, re-checked

| | Question | Re-run result |
|---|---|---|
| H1 | Can we see the storm in the flights data? | Yes: cancellations rose from 0.7 % to 25.0 % (36×). |
| H2 | Can we see the storm in the weather data? | Yes: a temperature drop of −19 to −35 °C within 24 h at all storm airports. |
| H3 | Is weather correlated with cancellations and delays? | Partly: moderate correlation (snow hours vs. % cancelled: Spearman 0.35). |
| H4 | Are there anomalies? | Yes: 98 % of Southwest’s cancellations after the storm were coded “airline”, not weather. |

## What I did / what Claude did

| Me | Claude |
|---|---|
| Defined the project and what “reproducible” should mean | Wrote the re-run script and the comparison logic |
| Exported and checked the data | Collected the 45 numbers from the original slides |
| Reviewed every difference and decided which ones are real errors | Wrote the GitHub Action and this README |
| Set up the repository and the automation | Explained the results |

## Run it yourself

```bash
pip install -r requirements.txt
python src/rerun.py            # add --strict to fail when a number differs
```

## Airports

BUF Buffalo · ORD Chicago O’Hare · MDW Chicago Midway · DEN Denver · PHX Phoenix (control airport, no storm)

## Data sources

- **Flights:** US Bureau of Transportation Statistics (BTS), *On-Time Reporting Carrier On-Time Performance*.
- **Weather:** [Meteostat](https://meteostat.net) hourly data (via RapidAPI), licensed under CC BY-NC 4.0
  (attribution required, non-commercial use).

The original analysis was a bootcamp group project (neuefische Data Analytics, 2026).

## Author

**Majid Vazifeh Amandi** · [LinkedIn](https://www.linkedin.com/in/majid-vazifeh-amandi) · [GitHub](https://github.com/majid-vazifeh-amandi)
