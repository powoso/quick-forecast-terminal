# Quick Forecast

Fast temperature-threshold probabilities for prediction-market style decisions, powered by the Open-Meteo ensemble API.

## Features

- `quick-forecast.py`: CLI forecast table
- `quick-forecast-web.py`: browser "web terminal" with strong UX
- No mandatory dependencies (optional `rich` for enhanced CLI formatting)

## Requirements

- Python 3.9+
- Internet access (for Open-Meteo API requests)

## Install

```bash
git clone https://github.com/<your-username>/quick-forecast-terminal.git
cd quick-forecast-terminal
```

Optional (better CLI table styling):

```bash
python3 -m pip install rich
```

## CLI Usage

```bash
python3 quick-forecast.py "New York" --date 2026-03-01
```

Arguments:

- `city` (required), for example `"Chicago"`
- `--date` (optional): `YYYY-MM-DD` (defaults to today)

## Web Terminal Usage

```bash
python3 quick-forecast-web.py --host 127.0.0.1 --port 8080
```

Then open:

- `http://127.0.0.1:8080`

In the command box, try:

- `quick-forecast "New York" --date 2026-03-01`
- `Los Angeles`

## Notes

- Probabilities are based on ensemble member daily highs.
- Thresholds are auto-generated in 5°F steps around the ensemble mean.
