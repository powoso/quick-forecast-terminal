#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import math
import statistics
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

try:
    from rich.console import Console
    from rich.table import Table
except ImportError:
    Console = None
    Table = None


def fetch_json(base_url, params):
    url = f"{base_url}?{urlencode(params)}"
    with urlopen(url, timeout=12) as resp:
        return json.load(resp)


def geocode_city(city):
    data = fetch_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": city, "count": 1, "language": "en", "format": "json"},
    )
    if not data.get("results"):
        raise ValueError(f"No city match found for '{city}'.")
    return data["results"][0]


def fetch_ensemble(lat, lon, date_str):
    return fetch_json(
        "https://ensemble-api.open-meteo.com/v1/ensemble",
        {
            "latitude": round(lat, 4),
            "longitude": round(lon, 4),
            "hourly": "temperature_2m",
            "start_date": date_str,
            "end_date": date_str,
            "temperature_unit": "fahrenheit",
            "timezone": "auto",
        },
    )


def member_daily_highs(hourly, date_str):
    idx = [i for i, t in enumerate(hourly["time"]) if t.startswith(date_str)]
    keys = sorted(k for k in hourly if k.startswith("temperature_2m_member"))
    if not keys and "temperature_2m" in hourly:
        keys = ["temperature_2m"]
    highs = []
    for key in keys:
        vals = [hourly[key][i] for i in idx if hourly[key][i] is not None]
        if vals:
            highs.append(max(vals))
    if not highs:
        raise ValueError("No ensemble temperature data returned for this date.")
    return highs


def default_thresholds(mean_temp):
    start = int(math.floor(mean_temp / 5.0) * 5) - 10
    return [start + i * 5 for i in range(6)]


def confidence_label(prob_above):
    certainty = max(prob_above, 100 - prob_above)
    if certainty >= 97:
        return "Very High"
    if certainty >= 85:
        return "High"
    if certainty >= 65:
        return "Medium"
    return "Low"


def fmt_date(date_str):
    return dt.date.fromisoformat(date_str).strftime("%B %-d, %Y")


def print_plain(title, mean, low, high, n_models, rows):
    print(title)
    print("━" * len(title))
    print(f"Ensemble mean: {mean:.1f}°F | Spread: {low:.0f}-{high:.0f}°F | Models: {n_models}\n")
    print(f"{'Threshold':<12}{'Prob Above':<13}{'Prob Below':<13}{'Confidence'}")
    print("─" * 50)
    for thr, pa, pb, conf in rows:
        print(f"{thr:>2.0f}°F{'':<8}{pa:>5.1f}%{'':<7}{pb:>5.1f}%{'':<7}{conf}")


def print_rich(title, mean, low, high, n_models, rows):
    if Console is None or Table is None:
        print_plain(title, mean, low, high, n_models, rows)
        return
    c = Console()
    c.print(f"[bold]{title}[/bold]")
    c.print("━" * len(title))
    c.print(
        f"Ensemble mean: [bold]{mean:.1f}°F[/bold] | Spread: [bold]{low:.0f}-{high:.0f}°F[/bold] | Models: [bold]{n_models}[/bold]\n"
    )
    table = Table(show_header=True, header_style="bold")
    table.add_column("Threshold", justify="right")
    table.add_column("Prob Above", justify="right")
    table.add_column("Prob Below", justify="right")
    table.add_column("Confidence")
    for thr, pa, pb, conf in rows:
        table.add_row(f"{thr:.0f}°F", f"{pa:.1f}%", f"{pb:.1f}%", conf)
    c.print(table)


def main():
    p = argparse.ArgumentParser(description="Quick Open-Meteo ensemble threshold forecast.")
    p.add_argument("city", help='City name, e.g. "New York"')
    p.add_argument("--date", default=dt.date.today().isoformat(), help="Forecast date (YYYY-MM-DD)")
    args = p.parse_args()
    try:
        dt.date.fromisoformat(args.date)
        geo = geocode_city(args.city)
        hourly = fetch_ensemble(geo["latitude"], geo["longitude"], args.date)["hourly"]
        highs = member_daily_highs(hourly, args.date)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    mean_t = statistics.mean(highs)
    rows = []
    for thr in default_thresholds(mean_t):
        p_above = 100.0 * sum(v > thr for v in highs) / len(highs)
        p_below = 100.0 - p_above
        rows.append((thr, p_above, p_below, confidence_label(p_above)))

    city_label = "NYC" if geo.get("name") == "New York" and geo.get("country_code") == "US" else geo.get("name", args.city)
    title = f"{city_label} High Temperature Forecast for {fmt_date(args.date)}"
    print_rich(title, mean_t, min(highs), max(highs), len(highs), rows)


if __name__ == "__main__":
    main()
