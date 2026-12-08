"""
Reproducibility check of a data analysis: "Weather vs. Flights – Winter Storm Elliott (Dec 2022)".

Reads the two dbt prep tables exported as CSV (data/), recomputes every number that the
original presentation shows, compares them with original_numbers.json and writes:
  reports/results.json   – all re-computed values
  reports/report.md      – comparison table (original vs. re-run) + notes
  reports/figures/*.png  – charts
"""
import json
import math
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
AIRPORTS = ["BUF", "MDW", "DEN", "ORD", "PHX"]
SNOW_CODES = [14, 15, 16, 21, 22]          # Meteostat: snowfall + snow showers
REASONS = {"A": "airline", "B": "weather", "C": "air traffic system (NAS)", "D": "security"}


# ---------------------------------------------------------------- helpers
def pct(x):
    return round(float(x) * 100, 1)


def spearman(a, b):
    """Spearman correlation without scipy: Pearson on ranks (pairwise complete)."""
    df = pd.concat([a, b], axis=1).dropna()
    return float(df.iloc[:, 0].rank().corr(df.iloc[:, 1].rank()))


def pearson(a, b):
    df = pd.concat([a, b], axis=1).dropna()
    return float(df.iloc[:, 0].corr(df.iloc[:, 1]))


def chi_square_2x2(table):
    """Pearson chi-square test for a 2x2 table, df = 1, p = erfc(sqrt(chi2 / 2))."""
    (a, b), (c, d) = table
    n = a + b + c + d
    rows, cols = (a + b, c + d), (a + c, b + d)
    obs = [[a, b], [c, d]]
    chi2 = sum((obs[i][j] - rows[i] * cols[j] / n) ** 2 / (rows[i] * cols[j] / n)
               for i in range(2) for j in range(2))
    return chi2, math.erfc(math.sqrt(chi2 / 2))


def flight_period(day):
    # H1 periods: normal = Dec 1–20 and 31, storm = 21–26, aftermath = 27–30
    if 21 <= day <= 26:
        return "storm"
    if 27 <= day <= 30:
        return "aftermath"
    return "normal"


def date_ranges(dates):
    """['2022-12-24', '2022-12-25', ...] -> 'Dec 24–27'"""
    if not dates:
        return "none"
    days = sorted(pd.to_datetime(d).day for d in dates)
    parts, start, prev = [], days[0], days[0]
    for d in days[1:] + [None]:
        if d is not None and d == prev + 1:
            prev = d
            continue
        parts.append(f"Dec {start}" if start == prev else f"Dec {start}–{prev}")
        if d is not None:
            start = prev = d
    return ", ".join(parts)


# ---------------------------------------------------------------- load
def load():
    flights = pd.read_csv(
        DATA / "prep_flights.csv",
        usecols=["flight_date", "airline", "origin", "dep_delay", "cancelled", "cancellation_code"],
        parse_dates=["flight_date"],
    )
    weather = pd.read_csv(
        DATA / "prep_weather_hourly.csv",
        usecols=["airport_code", "local_timestamp", "local_date", "temp_c", "wind_speed_kmh",
                 "precipitation_mm", "pressure_hpa", "condition_code"],
        parse_dates=["local_timestamp", "local_date"],
    )
    flights = flights[flights["origin"].isin(AIRPORTS)].copy()
    flights["day"] = flights["flight_date"].dt.day
    flights["period"] = flights["day"].map(flight_period)
    flights["carrier"] = flights["airline"].eq("WN").map({True: "Southwest", False: "Other"})
    weather["is_snow"] = weather["condition_code"].isin(SNOW_CODES)
    return flights, weather


# ---------------------------------------------------------------- hypotheses
def h1(f, r):
    by = f.groupby("period")
    r["H1_cancel_rate_normal_pct"] = pct(by["cancelled"].mean()["normal"])
    r["H1_cancel_rate_storm_pct"] = pct(by["cancelled"].mean()["storm"])
    r["H1_cancel_rate_aftermath_pct"] = pct(by["cancelled"].mean()["aftermath"])
    r["H1_storm_vs_normal_x"] = round(by["cancelled"].mean()["storm"] / by["cancelled"].mean()["normal"], 1)
    flown = f[f["cancelled"] == 0].groupby("period")["dep_delay"].mean()   # delay of flights that flew
    r["H1_avg_dep_delay_normal_min"] = round(flown["normal"], 1)
    r["H1_avg_dep_delay_storm_min"] = round(flown["storm"], 1)
    r["H1_cancelled_with_delay_value_n"] = int(((f["cancelled"] == 1) & f["dep_delay"].notna()).sum())
    r["H1_cancelled_storm_n"] = int(by["cancelled"].sum()["storm"])

    storm = f[f["period"] == "storm"]
    for ap, v in storm.groupby("origin")["cancelled"].mean().items():
        r[f"H1_storm_{ap}_pct"] = pct(v)
    sc = storm[storm["cancelled"] == 1]
    r["H1_storm_weather_coded_pct"] = pct((sc["cancellation_code"] == "B").mean())

    buf_daily = f[f["origin"] == "BUF"].groupby("flight_date")["cancelled"].mean()
    full = [d.strftime("%Y-%m-%d") for d, v in buf_daily.items() if v == 1]
    r["H1_BUF_full_closure_days"] = date_ranges(full)

    sub = f[f["origin"].isin(["BUF", "MDW", "DEN", "ORD"]) & f["period"].isin(["normal", "storm"])]
    t = pd.crosstab(sub["period"], sub["cancelled"]).loc[["normal", "storm"], [0, 1]].values
    chi2, p = chi_square_2x2(t)
    r["H1_chi_square_storm_airports"] = {"chi2": round(chi2, 1), "p_value": p}


def h2(w, r):
    for ap, g in w.groupby("airport_code"):
        temp = g.set_index("local_timestamp")["temp_c"].sort_index()
        ago = temp.copy()
        ago.index = ago.index + pd.Timedelta(hours=24)          # value 24 h earlier
        drop = (temp - ago.reindex(temp.index)).dropna()
        r[f"H2_drop24h_{ap}_c"] = round(float(drop.min()), 1)
        r[f"H2_drop24h_{ap}_at"] = str(drop.idxmin())

    storm = w[w["local_date"].dt.day.between(21, 26)]
    buf_storm = storm[storm["airport_code"] == "BUF"]
    r["H2_BUF_snow_hours_per_day_storm"] = round(buf_storm["is_snow"].sum() / 6, 1)
    buf_base = w[(w["airport_code"] == "BUF") & w["local_date"].dt.day.between(1, 20)]
    r["H2_BUF_snow_hours_per_day_baseline"] = round(buf_base["is_snow"].sum() / 20, 1)
    r["H2_BUF_max_wind_kmh"] = round(float(buf_storm["wind_speed_kmh"].max()), 1)
    r["H2_BUF_min_pressure_hpa"] = round(float(buf_storm["pressure_hpa"].min()), 1)


def daily_table(f, w):
    wd = (w[w["local_date"].dt.day.between(1, 30) & (w["local_date"].dt.month == 12)]
          .groupby(["airport_code", "local_date"])
          .agg(min_temp_c=("temp_c", "min"), max_wind_kmh=("wind_speed_kmh", "max"),
               total_prcp_mm=("precipitation_mm", "sum"), snow_hours=("is_snow", "sum"))
          .reset_index())
    fd = (f[f["day"].between(1, 30)]
          .assign(weather_cancel=lambda d: (d["cancellation_code"] == "B").astype(int))
          .groupby(["origin", "flight_date"])
          .agg(n=("cancelled", "size"), cancelled=("cancelled", "sum"),
               weather_cancelled=("weather_cancel", "sum"), avg_dep_delay=("dep_delay", "mean"))
          .reset_index()
          .rename(columns={"origin": "airport_code", "flight_date": "local_date"}))
    d = wd.merge(fd, on=["airport_code", "local_date"], how="inner")
    d["cancel_rate_pct"] = 100 * d["cancelled"] / d["n"]
    return d


def h3(f, w, r):
    d = daily_table(f, w)
    r["H3_n_airport_days"] = int(len(d))
    pairs = {"snow": "snow_hours", "mintemp": "min_temp_c", "maxwind": "max_wind_kmh", "prcp": "total_prcp_mm"}
    for key, col in pairs.items():
        r[f"H3_{key}_vs_cancel_spearman"] = round(spearman(d[col], d["cancel_rate_pct"]), 2)
        r[f"H3_{key}_vs_cancel_pearson"] = round(pearson(d[col], d["cancel_rate_pct"]), 2)
    r["H3_cold_vs_delay_pearson"] = round(pearson(d["min_temp_c"], d["avg_dep_delay"]), 2)
    r["H3_cold_vs_delay_spearman"] = round(spearman(d["min_temp_c"], d["avg_dep_delay"]), 2)
    share = d.groupby("airport_code")[["cancelled", "weather_cancelled"]].sum()
    for ap, row in share.iterrows():
        r[f"H3_weather_share_{ap}_pct"] = pct(row["weather_cancelled"] / row["cancelled"])
    return d


def h4(f, w, r):
    daily = f.groupby(["flight_date", "carrier"])["cancelled"].mean().unstack()
    wn = daily["Southwest"]
    r["H4_WN_peak_cancel_pct"] = pct(wn.max())
    r["H4_WN_peak_day"] = wn.idxmax().strftime("%Y-%m-%d")

    after = f[(f["period"] == "aftermath") & (f["cancelled"] == 1)]
    for grp, key in [("Southwest", "WN"), ("Other", "other")]:
        g = after[after["carrier"] == grp]
        r[f"H4_{key}_aftermath_airline_coded_pct"] = pct((g["cancellation_code"] == "A").mean())
    r["H4_WN_share_of_flights_pct"] = pct((f["airline"] == "WN").mean())
    r["H4_WN_flights_n"] = int((f["airline"] == "WN").sum())

    phx = f[f["origin"] == "PHX"]
    rates = phx.groupby(["period", "carrier"])["cancelled"].mean()
    r["H4_PHX_WN_storm_pct"] = pct(rates[("storm", "Southwest")])
    r["H4_PHX_WN_aftermath_pct"] = pct(rates[("aftermath", "Southwest")])
    r["H4_PHX_other_storm_pct"] = pct(rates[("storm", "Other")])
    r["H4_PHX_other_aftermath_pct"] = pct(rates[("aftermath", "Other")])

    pw = w[w["airport_code"] == "PHX"]
    r["H4_PHX_max_wind_kmh"] = round(float(pw.groupby("local_date")["wind_speed_kmh"].mean().max()), 1)
    r["H4_PHX_max_wind_hourly_kmh"] = round(float(pw["wind_speed_kmh"].max()), 1)
    return daily


# ---------------------------------------------------------------- charts
def charts(f, daily_wn, d):
    FIGS.mkdir(parents=True, exist_ok=True)

    rate = f.groupby(["flight_date", "origin"])["cancelled"].mean().unstack() * 100
    ax = rate[AIRPORTS].plot(figsize=(11, 4.5))
    ax.axvspan(pd.Timestamp("2022-12-21"), pd.Timestamp("2022-12-27"), color="grey", alpha=.15, label="storm")
    ax.set(title="Re-run: share of departures cancelled per day", ylabel="% cancelled", xlabel="")
    ax.legend(title="Airport")
    plt.tight_layout(); plt.savefig(FIGS / "cancellations_per_day.png", dpi=150); plt.close()

    ax = (daily_wn * 100).plot(figsize=(11, 4.5))
    ax.axvspan(pd.Timestamp("2022-12-21"), pd.Timestamp("2022-12-27"), color="grey", alpha=.15)
    ax.set(title="Re-run: Southwest vs. other airlines, daily cancellation rate", ylabel="% cancelled", xlabel="")
    plt.tight_layout(); plt.savefig(FIGS / "southwest_vs_others.png", dpi=150); plt.close()

    fig, ax = plt.subplots(figsize=(7, 5))
    for ap, g in d.groupby("airport_code"):
        ax.scatter(g["snow_hours"], g["cancel_rate_pct"], label=ap, alpha=.7)
    ax.set(title="Re-run: snow hours vs. cancellations (airport-days)", xlabel="snow hours per day", ylabel="% cancelled")
    ax.legend(); plt.tight_layout(); plt.savefig(FIGS / "snow_vs_cancellations.png", dpi=150); plt.close()


# ---------------------------------------------------------------- compare + report
def compare(results, original):
    rows = []
    for key, spec in original.items():
        if key.startswith("_"):
            continue
        orig_v = spec["value"]
        rerun_v = results.get(key)
        if key == "H3_cold_vs_delay":                 # the slide doesn't say which method
            rerun_v = results["H3_cold_vs_delay_pearson"]
        if isinstance(orig_v, str):
            ok = str(rerun_v) == orig_v
        else:
            ok = rerun_v is not None and abs(float(rerun_v) - float(orig_v)) <= spec.get("tol", 0) + 1e-9
        rows.append({"key": key, "slide": spec["slide"], "label": spec["label"],
                     "original": orig_v, "rerun": rerun_v, "status": "match" if ok else "DIFFERS"})
    return rows


def notes(results):
    return [
        f"**Cold vs. delays:** Pearson = {results['H3_cold_vs_delay_pearson']}, "
        f"Spearman = {results['H3_cold_vs_delay_spearman']}. The slide shows the Pearson value "
        f"without naming the method; the heatmap on the same slide shows Spearman.",
        f"**Buffalo closure:** 100 % of BUF departures were cancelled on "
        f"{results['H1_BUF_full_closure_days']} (local flight dates).",
        f"**PHX wind:** highest daily average = {results['H4_PHX_max_wind_kmh']} km/h, "
        f"highest single hour = {results['H4_PHX_max_wind_hourly_kmh']} km/h.",
        f"**Chi-square (storm airports, normal vs. storm):** chi² = "
        f"{results['H1_chi_square_storm_airports']['chi2']}, p = "
        f"{results['H1_chi_square_storm_airports']['p_value']:.1e}.",
        f"**Delays** are averaged over flights that actually flew. "
        f"{results['H1_cancelled_with_delay_value_n']} cancelled flights still carry a dep_delay value in the data "
        f"and are left out.",
    ]


def write_report(rows, results):
    n_ok = sum(r["status"] == "match" for r in rows)
    lines = [
        "# Reproducibility report: Weather vs. Flights – Winter Storm Elliott",
        "",
        f"**{n_ok} of {len(rows)} numbers match** the original analysis "
        f"({len(rows) - n_ok} {'differs' if len(rows) - n_ok == 1 else 'differ'}).",
        "",
        "| Slide | Number | Original | Re-run | Status |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        mark = "✅ match" if r["status"] == "match" else "⚠️ differs"
        lines.append(f"| {r['slide']} | {r['label']} | {r['original']} | {r['rerun']} | {mark} |")
    lines += ["", "## Notes", ""] + [f"- {n}" for n in notes(results)]
    lines += ["", "## Charts", "",
              "![Cancellations per day](figures/cancellations_per_day.png)", "",
              "![Southwest vs. others](figures/southwest_vs_others.png)", "",
              "![Snow vs. cancellations](figures/snow_vs_cancellations.png)", ""]
    text = "\n".join(lines)
    (REPORTS / "report.md").write_text(text, encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:                                   # show the report on the GitHub Actions run page
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write(text.split("## Charts")[0])
    return n_ok


def main():
    REPORTS.mkdir(exist_ok=True)
    flights, weather = load()
    results = {"rows_flights": len(flights), "rows_weather": len(weather)}
    h1(flights, results)
    h2(weather, results)
    d = h3(flights, weather, results)
    daily_wn = h4(flights, weather, results)
    charts(flights, daily_wn, d)

    (REPORTS / "results.json").write_text(json.dumps(results, indent=2, default=str), encoding="utf-8")
    original = json.loads((ROOT / "original_numbers.json").read_text(encoding="utf-8"))
    rows = compare(results, original)
    n_ok = write_report(rows, results)
    print(f"{n_ok}/{len(rows)} numbers match. Report: reports/report.md")
    if "--strict" in sys.argv and n_ok < len(rows):
        sys.exit(1)


if __name__ == "__main__":
    main()
