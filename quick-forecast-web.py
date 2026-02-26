#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import math
import statistics
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlencode, urlparse
from urllib.request import urlopen

HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Quick Forecast Terminal</title>
  <style>
    :root {
      --bg-1: #0f1720;
      --bg-2: #17212b;
      --panel: #111a24;
      --panel-2: #1a2531;
      --line: #2e3f50;
      --text: #e9f1f7;
      --muted: #9fb1c0;
      --accent: #64d6a4;
      --warn: #f3c96a;
      --danger: #ff7b72;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-height: 100vh;
      font-family: "IBM Plex Mono", "JetBrains Mono", Menlo, Consolas, monospace;
      color: var(--text);
      background:
        radial-gradient(1200px 600px at 15% -20%, #28435a 0%, transparent 60%),
        radial-gradient(800px 500px at 85% 120%, #1f4d3c 0%, transparent 60%),
        linear-gradient(170deg, var(--bg-1), var(--bg-2));
      display: grid;
      place-items: center;
      padding: 20px;
    }
    .terminal {
      width: min(980px, 100%);
      background: linear-gradient(180deg, rgba(26,37,49,.95), rgba(17,26,36,.97));
      border: 1px solid #324353;
      border-radius: 14px;
      box-shadow: 0 22px 60px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.03);
      overflow: hidden;
    }
    .topbar {
      padding: 12px 16px;
      background: #0e1620;
      border-bottom: 1px solid #2a3948;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .dots { display: flex; gap: 8px; }
    .dot { width: 10px; height: 10px; border-radius: 999px; }
    .dot.red { background: #ff5f57; }
    .dot.yellow { background: #febc2e; }
    .dot.green { background: #28c840; }
    .title { color: #b6c5d2; font-size: 13px; letter-spacing: .2px; }
    .body { padding: 16px; }
    .help {
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
      margin-bottom: 12px;
    }
    .cmdline {
      display: grid;
      grid-template-columns: auto 1fr auto;
      gap: 10px;
      align-items: center;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: var(--panel);
      padding: 10px 12px;
    }
    .prompt { color: var(--accent); font-weight: 600; }
    .cmdline input {
      width: 100%;
      border: none;
      outline: none;
      background: transparent;
      color: var(--text);
      font: inherit;
      font-size: 15px;
    }
    .buttonbar {
      display: flex;
      gap: 8px;
      margin-top: 10px;
      flex-wrap: wrap;
    }
    button {
      border: 1px solid #355168;
      border-radius: 9px;
      background: #163246;
      color: #d9e8f2;
      padding: 8px 12px;
      font: inherit;
      font-size: 13px;
      cursor: pointer;
      transition: 120ms ease;
    }
    button:hover { transform: translateY(-1px); border-color: #5f8cae; }
    button.secondary { background: #182632; border-color: #334a5e; color: #c5d4df; }
    button:disabled { opacity: .6; cursor: wait; transform: none; }
    .output {
      margin-top: 14px;
      border: 1px solid var(--line);
      border-radius: 10px;
      background: #0f1923;
      padding: 14px;
      min-height: 280px;
      overflow-x: auto;
    }
    .row { display: flex; gap: 8px; align-items: center; margin-bottom: 10px; color: #b5c5d3; }
    .row .prompt { min-width: 14px; }
    .titleline { font-size: 20px; font-weight: 700; margin: 6px 0 2px; }
    .underline { color: #6f8497; margin-bottom: 10px; white-space: nowrap; }
    .stats {
      color: #d8e6f0;
      margin-bottom: 16px;
      font-size: 14px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      min-width: 560px;
      color: #e5edf4;
    }
    th, td {
      text-align: left;
      padding: 8px 10px;
      border-bottom: 1px solid #27394a;
      font-size: 14px;
    }
    th { color: #b8c8d6; font-size: 13px; letter-spacing: .2px; }
    td.num, th.num { text-align: right; }
    .badge {
      font-size: 12px;
      padding: 2px 8px;
      border-radius: 999px;
      display: inline-block;
      border: 1px solid transparent;
      white-space: nowrap;
    }
    .very-high { color: #d0f9e6; background: #1d4f3b; border-color: #2f7f60; }
    .high { color: #e9f5dd; background: #4b5730; border-color: #81984a; }
    .medium { color: #f6e9cc; background: #5c4c2b; border-color: #9d844a; }
    .low { color: #ffd7d3; background: #5a2e2c; border-color: #8f4742; }
    .muted { color: var(--muted); font-size: 13px; }
    .error { color: var(--danger); }
    .spinner {
      width: 14px;
      height: 14px;
      border: 2px solid #49667e;
      border-top-color: #7bd9b2;
      border-radius: 50%;
      animation: spin 1s linear infinite;
      display: inline-block;
      vertical-align: middle;
      margin-right: 8px;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    @media (max-width: 640px) {
      .titleline { font-size: 17px; }
      .body { padding: 12px; }
      .output { padding: 10px; min-height: 240px; }
    }
  </style>
</head>
<body>
  <div class="terminal">
    <div class="topbar">
      <div class="dots">
        <span class="dot red"></span>
        <span class="dot yellow"></span>
        <span class="dot green"></span>
      </div>
      <div class="title">quick-forecast web terminal</div>
    </div>
    <div class="body">
      <div class="help">
        Type a command like <strong>quick-forecast "New York" --date 2026-03-01</strong> or just <strong>Chicago</strong>.
      </div>
      <form id="form" class="cmdline">
        <span class="prompt">$</span>
        <input id="command" autocomplete="off" spellcheck="false" value='quick-forecast "New York" --date {today}' />
        <button id="runBtn" type="submit">Run</button>
      </form>
      <div class="buttonbar">
        <button type="button" id="todayBtn" class="secondary">Use Today</button>
        <button type="button" id="sampleBtn" class="secondary">Load Sample</button>
        <button type="button" id="clearBtn" class="secondary">Clear Output</button>
      </div>
      <div id="output" class="output">
        <div class="muted">Forecast output will appear here.</div>
      </div>
    </div>
  </div>
  <script>
    const todayISO = () => new Date().toISOString().slice(0, 10);
    const out = document.getElementById("output");
    const form = document.getElementById("form");
    const commandInput = document.getElementById("command");
    const runBtn = document.getElementById("runBtn");
    document.getElementById("todayBtn").onclick = () => {
      const parsed = parseCommand(commandInput.value);
      const city = parsed.city || "New York";
      commandInput.value = `quick-forecast "${city}" --date ${todayISO()}`;
      commandInput.focus();
    };
    document.getElementById("sampleBtn").onclick = () => {
      commandInput.value = 'quick-forecast "New York" --date 2026-03-01';
      commandInput.focus();
    };
    document.getElementById("clearBtn").onclick = () => {
      out.innerHTML = '<div class="muted">Forecast output will appear here.</div>';
    };

    function tokenize(input) {
      const tokens = [];
      const re = /"([^"]*)"|'([^']*)'|(\\S+)/g;
      let m;
      while ((m = re.exec(input)) !== null) tokens.push(m[1] ?? m[2] ?? m[3]);
      return tokens;
    }

    function parseCommand(cmd) {
      const tokens = tokenize((cmd || "").trim());
      if (!tokens.length) return { error: "Enter a city or command." };
      let i = 0;
      if (tokens[0] === "quick-forecast" || tokens[0] === "forecast") i = 1;
      if ((tokens[0] === "python" || tokens[0] === "python3") && tokens[1] && tokens[1].includes("quick-forecast")) i = 2;
      let city = [];
      let date = "";
      while (i < tokens.length) {
        if (tokens[i] === "--date") {
          date = tokens[i + 1] || "";
          i += 2;
          continue;
        }
        if (tokens[i].startsWith("--")) {
          i += 1;
          continue;
        }
        city.push(tokens[i]);
        i += 1;
      }
      if (!city.length) return { error: "City is missing." };
      return { city: city.join(" "), date: date || todayISO() };
    }

    function badgeClass(label) {
      const k = label.toLowerCase().replace(" ", "-");
      if (k === "very-high" || k === "high" || k === "medium") return k;
      return "low";
    }

    function renderLoading(cmd) {
      out.innerHTML = `
        <div class="row"><span class="prompt">$</span><span>${cmd}</span></div>
        <div class="muted"><span class="spinner"></span>Fetching ensemble models...</div>
      `;
    }

    function renderError(cmd, msg) {
      out.innerHTML = `
        <div class="row"><span class="prompt">$</span><span>${cmd}</span></div>
        <div class="error">Error: ${msg}</div>
      `;
    }

    function renderForecast(cmd, f) {
      const rows = f.rows.map(r => `
        <tr>
          <td>${r.threshold}°F</td>
          <td class="num">${r.prob_above.toFixed(1)}%</td>
          <td class="num">${r.prob_below.toFixed(1)}%</td>
          <td><span class="badge ${badgeClass(r.confidence)}">${r.confidence}</span></td>
        </tr>
      `).join("");
      out.innerHTML = `
        <div class="row"><span class="prompt">$</span><span>${cmd}</span></div>
        <div class="titleline">${f.title}</div>
        <div class="underline">${"━".repeat(Math.max(28, f.title.length))}</div>
        <div class="stats">
          Ensemble mean: <strong>${f.ensemble_mean.toFixed(1)}°F</strong>
          | Spread: <strong>${Math.round(f.spread_low)}-${Math.round(f.spread_high)}°F</strong>
          | Models: <strong>${f.model_count}</strong>
        </div>
        <table>
          <thead>
            <tr>
              <th>Threshold</th>
              <th class="num">Prob Above</th>
              <th class="num">Prob Below</th>
              <th>Confidence</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      `;
    }

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const cmd = commandInput.value.trim();
      const parsed = parseCommand(cmd);
      if (parsed.error) {
        renderError(cmd || "(empty)", parsed.error);
        return;
      }
      if (!/^\\d{4}-\\d{2}-\\d{2}$/.test(parsed.date)) {
        renderError(cmd, "Date must be YYYY-MM-DD.");
        return;
      }
      runBtn.disabled = true;
      renderLoading(cmd);
      try {
        const resp = await fetch("/api/forecast", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ city: parsed.city, date: parsed.date })
        });
        const data = await resp.json();
        if (!resp.ok || !data.ok) throw new Error(data.error || "Failed to fetch forecast.");
        renderForecast(cmd, data.forecast);
      } catch (err) {
        renderError(cmd, err.message);
      } finally {
        runBtn.disabled = false;
      }
    });
  </script>
</body>
</html>
"""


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


def format_date(date_str):
    return dt.date.fromisoformat(date_str).strftime("%B %d, %Y").replace(" 0", " ")


def build_forecast(city, date_str):
    dt.date.fromisoformat(date_str)
    geo = geocode_city(city)
    hourly = fetch_ensemble(geo["latitude"], geo["longitude"], date_str)["hourly"]
    highs = member_daily_highs(hourly, date_str)
    mean_t = statistics.mean(highs)
    rows = []
    for thr in default_thresholds(mean_t):
        p_above = 100.0 * sum(v > thr for v in highs) / len(highs)
        rows.append(
            {
                "threshold": thr,
                "prob_above": p_above,
                "prob_below": 100.0 - p_above,
                "confidence": confidence_label(p_above),
            }
        )
    city_label = "NYC" if geo.get("name") == "New York" and geo.get("country_code") == "US" else geo.get("name", city)
    return {
        "title": f"{city_label} High Temperature Forecast for {format_date(date_str)}",
        "ensemble_mean": mean_t,
        "spread_low": min(highs),
        "spread_high": max(highs),
        "model_count": len(highs),
        "rows": rows,
    }


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_html(self, html):
        data = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            today = dt.date.today().isoformat()
            self.send_html(HTML.replace("{today}", today))
            return
        if path == "/api/health":
            self.send_json(200, {"ok": True})
            return
        self.send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/forecast":
            self.send_json(404, {"ok": False, "error": "Not found"})
            return
        size = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(size) or b"{}")
        except Exception:
            self.send_json(400, {"ok": False, "error": "Invalid JSON body."})
            return
        city = str(payload.get("city", "")).strip()
        date_str = str(payload.get("date", dt.date.today().isoformat())).strip()
        if not city:
            self.send_json(400, {"ok": False, "error": "City is required."})
            return
        try:
            forecast = build_forecast(city, date_str)
            self.send_json(200, {"ok": True, "forecast": forecast})
        except ValueError as e:
            self.send_json(400, {"ok": False, "error": str(e)})
        except Exception as e:
            self.send_json(500, {"ok": False, "error": f"Upstream API error: {e}"})

    def log_message(self, format, *args):
        pass


def main():
    p = argparse.ArgumentParser(description="Web terminal for quick weather threshold forecasts.")
    p.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p.add_argument("--port", type=int, default=8080, help="Bind port (default: 8080)")
    args = p.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Quick Forecast Web Terminal running at http://{args.host}:{args.port}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
