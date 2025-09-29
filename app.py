from flask import Flask, request, redirect, url_for, send_file, render_template_string
import os
from crop_ai import geocode_nominatim, get_soil, get_weather, generate_crop_suggestions
from pathlib import Path
import re

app = Flask(__name__)
APP_ROOT = Path(__file__).parent.resolve()
TXT_PATH = APP_ROOT / "crop_suggestions.txt"

INDEX_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>Krishi Sakhi • Input</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
  <style>
    body{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial}
    .grain { background-image: radial-gradient(rgba(255,255,255,0.02) 1px, transparent 1px); background-size: 3px 3px; }
  </style>
</head>
<body class="grain bg-gradient-to-br from-emerald-950 via-slate-900 to-slate-800 min-h-screen text-emerald-100 antialiased">
  <main class="max-w-5xl mx-auto p-6">
    <header class="flex items-center justify-between mb-8">
      <div class="flex items-center gap-4">
        <div class="w-14 h-14 bg-gradient-to-tr from-amber-600 to-emerald-600 rounded-xl flex items-center justify-center shadow-lg ring-1 ring-amber-400/20">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" class="text-amber-100">
            <path d="M12 2v20" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M5 12c2-4 6-6 7-6s5 2 7 6c-2 4-6 6-7 6s-5-2-7-6z" stroke="currentColor" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
        </div>
        <div>
          <h1 class="text-3xl font-extrabold text-emerald-100">Krishi Sakhi</h1>
          <p class="text-sm text-emerald-200/80 mt-1">Your friendly farm assistant — local crop advice tailored to your land.</p>
        </div>
      </div>

      <div class="text-right">
        <span class="inline-block px-3 py-1 text-xs font-medium bg-amber-800/20 backdrop-blur rounded-md text-amber-200 border border-amber-700/10">Local · Privacy-first</span>
      </div>
    </header>

    <!-- hero with stylized field SVG -->
    <section class="relative rounded-2xl overflow-hidden mb-6">
      <div class="w-full h-44 bg-gradient-to-br from-emerald-900 to-emerald-800 rounded-2xl flex items-center justify-center">
        <svg width="420" height="120" viewBox="0 0 420 120" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="0" y="0" width="420" height="120" rx="16" fill="url(#g)" opacity="0.06" />
          <defs>
            <linearGradient id="g" x1="0" x2="1">
              <stop offset="0%" stop-color="#ffffff" stop-opacity="0.06" />
              <stop offset="100%" stop-color="#000000" stop-opacity="0" />
            </linearGradient>
          </defs>
          <g transform="translate(10,20)" stroke="#A7F3D0" stroke-opacity="0.18" stroke-width="2">
            <path d="M0 60 Q80 20 160 60 T320 60" fill="none"/>
            <path d="M0 72 Q80 32 160 72 T320 72" fill="none"/>
          </g>
          <g transform="translate(20,10)">
            <circle cx="350" cy="70" r="28" fill="#FDE68A" opacity="0.08" />
          </g>
        </svg>
        <div class="absolute text-center">
          <h2 class="text-2xl font-bold text-amber-50 drop-shadow-lg">Smarter planting starts here</h2>
          <p class="mt-1 text-emerald-100/80">Enter your pincode to get tailored crop suggestions for your season and budget.</p>
        </div>
      </div>
    </section>

    <section class="bg-slate-800/60 backdrop-blur-sm shadow-lg rounded-2xl p-6 ring-1 ring-emerald-800/30">
      <form action="{{ url_for('results') }}" method="post" class="space-y-6">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <label class="text-sm font-medium text-amber-100">Pincode
            <input required name="pincode" type="text" inputmode="numeric" maxlength="6"
              placeholder="e.g. 682001"
              class="mt-2 block w-full rounded-lg border border-emerald-800 bg-slate-900/60 p-3 text-emerald-100 focus:outline-none focus:ring-2 focus:ring-amber-500/40"/>
          </label>

          <label class="text-sm font-medium text-amber-100">Season
            <select required name="season" class="mt-2 block w-full rounded-lg border border-emerald-800 bg-slate-900/60 p-3 text-emerald-100">
              <option value="kharif">Kharif (Jun–Oct)</option>
              <option value="rabi">Rabi (Nov–Mar)</option>
              <option value="summer">Summer (Apr–May)</option>
            </select>
          </label>

          <label class="text-sm font-medium text-amber-100">Budget (₹)
            <input required name="budget" type="number" min="0" step="1" value="50000"
              class="mt-2 block w-full rounded-lg border border-emerald-800 bg-slate-900/60 p-3 text-emerald-100"/>
          </label>
        </div>

        <div class="flex items-center justify-between">
          <p class="text-sm text-emerald-200/80">We geocode your pincode and analyze seasonal weather to recommend crops suited to your land.</p>
          <div class="flex items-center gap-3">
            <button type="submit" class="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-amber-500 text-slate-900 hover:bg-amber-400 shadow">
              Generate Suggestions
              <svg xmlns="http://www.w3.org/2000/svg" class="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14 5l7 7m0 0l-7 7m7-7H3"/></svg>
            </button>
          </div>
        </div>
      </form>
    </section>

    <footer class="mt-8 text-center text-sm text-amber-100/60">Krishi Sakhi • Practical, local, and farmer-friendly.</footer>
  </main>
</body>
</html>
"""

RESULTS_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <title>Krishi Sakhi • Recommendations</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap" rel="stylesheet">
  <style>
    body{font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,Helvetica,Arial}
    .grain { background-image: radial-gradient(rgba(255,255,255,0.02) 1px, transparent 1px); background-size: 3px 3px; }
  </style>
</head>
<body class="grain bg-gradient-to-br from-emerald-950 via-slate-900 to-slate-800 min-h-screen text-emerald-100 antialiased">
  <main class="max-w-7xl mx-auto p-6">
    <header class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-2xl font-extrabold text-amber-100 flex items-center gap-3">Krishi Sakhi — Crop Recommendations</h1>
        <p class="text-sm text-amber-200/80 mt-1">Location: <strong>{{ lat_lon }}</strong> • Soil: <strong>{{ soil }}</strong></p>
      </div>

      <div class="flex items-center gap-3">
        <a href="{{ url_for('index') }}" class="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-800 text-amber-200 shadow">← Modify</a>
        <a href="{{ url_for('download') }}" class="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-amber-500 text-slate-900 shadow">Save</a>
      </div>
    </header>

    <section class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
      <div class="bg-slate-800/60 rounded-2xl p-6 shadow-lg ring-1 ring-emerald-800/30">
        <h3 class="text-lg font-semibold text-amber-200 mb-3">Seasonal Snapshot</h3>
        <div class="flex flex-wrap gap-3">
          <div class="px-4 py-3 bg-emerald-900/40 rounded-lg border border-emerald-800">
            <div class="text-xs text-amber-200">Avg Temp</div>
            <div class="text-lg font-medium text-amber-100">{{ weather.avg_temp }}°C</div>
          </div>
          <div class="px-4 py-3 bg-emerald-900/40 rounded-lg border border-emerald-800">
            <div class="text-xs text-amber-200">Total Rainfall</div>
            <div class="text-lg font-medium text-amber-100">{{ weather.total_rainfall }} mm</div>
          </div>
          <div class="px-4 py-3 bg-emerald-900/40 rounded-lg border border-emerald-800">
            <div class="text-xs text-amber-200">Humidity</div>
            <div class="text-lg font-medium text-amber-100">{{ weather.avg_humidity }}%</div>
          </div>
        </div>

        <div class="mt-6 text-amber-100/80 text-sm">
          <p>Recommendations combine soil mapping, historical weather and agronomic rules. Use as a practical starting point and adapt to local conditions.</p>
        </div>
      </div>

      <div class="bg-slate-800/60 rounded-2xl p-6 shadow-lg ring-1 ring-emerald-800/30">
        <h3 class="text-lg font-semibold text-amber-200 mb-3">Quick Actions</h3>
        <ul class="space-y-3 text-sm text-amber-100/80">
          <li>Share with local extension agents for validation.</li>
          <li>Perform a soil test for precise fertilizer recommendations.</li>
          <li>Compare local market prices before scaling up.</li>
        </ul>
      </div>
    </section>

    <section class="mt-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
      {% for crop in crops %}
      <article class="relative bg-gradient-to-br from-slate-800/60 to-emerald-900/30 border border-emerald-800 rounded-2xl p-5 shadow-xl hover:shadow-2xl transition-transform transform hover:-translate-y-1">
        <div class="flex items-start gap-4">
          <div class="w-16 h-16 bg-amber-800/10 rounded-lg flex items-center justify-center text-amber-300 font-bold text-2xl shadow-inner">{{ crop.name[0] }}</div>
          <div class="flex-1">
            <h3 class="text-xl font-semibold text-amber-100">{{ crop.name }}</h3>
            <div class="mt-2 text-amber-100/85">
              {% for line in crop.explanation %}
                <p class="text-sm mb-1">{{ line }}</p>
              {% endfor %}
            </div>
          </div>
        </div>

        {% if crop.tips %}
        <div class="mt-4 border-t border-emerald-800/40 pt-4">
          <h4 class="text-sm font-medium text-amber-200">Practical tips</h4>
          <ul class="mt-2 list-disc list-inside text-sm text-amber-100/85 space-y-1">
            {% for tip in crop.tips %}
              <li>{{ tip }}</li>
            {% endfor %}
          </ul>
        </div>
        {% endif %}
      </article>
      {% endfor %}
    </section>

    <footer class="mt-8 text-center text-sm text-amber-200/60">Krishi Sakhi · Validate with local advisors before large investments.</footer>
  </main>
</body>
</html>
"""


def parse_crops_from_text(text: str):
    if not text:
        return []
    crops = []
    name_iter = list(re.finditer(r"\*\*(.+?)\*\*", text))
    if not name_iter:
        blocks = [b.strip() for b in re.split(r"\n\s*\n\s*\n", text) if b.strip()]
        for b in blocks:
            lines = [l.strip() for l in b.splitlines() if l.strip()]
            name = lines[0] if lines else "Crop"
            crops.append({"name": name, "explanation": lines[1:6], "tips": lines[6:]})
        return crops

    for i, m in enumerate(name_iter):
        name = m.group(1).strip()
        start = m.end()
        end = name_iter[i+1].start() if i+1 < len(name_iter) else len(text)
        block = text[start:end].strip()
        if "\n\n" in block:
            expl_text, tips_text = block.split("\n\n", 1)
        else:
            expl_text, tips_text = block, ""
        explanation_lines = [ln.strip() for ln in expl_text.splitlines() if ln.strip()]
        tips = re.findall(r"^\s*\d+\.\s*(.+)$", tips_text, flags=re.M)
        if not tips:
            tips = [ln.strip("- ").strip() for ln in tips_text.splitlines() if ln.strip()]
        crops.append({"name": name, "explanation": explanation_lines, "tips": tips})
    return crops


@app.route("/", methods=["GET"])
def index():
    return render_template_string(INDEX_HTML)


@app.route("/results", methods=["POST"])
def results():
    pincode = request.form.get("pincode", "").strip()
    season = request.form.get("season", "kharif").strip().lower()
    try:
        budget = float(request.form.get("budget") or 0)
    except ValueError:
        budget = 0.0

    lat_lon = geocode_nominatim(pincode)
    if not lat_lon:
        lat_lon = ["N/A", "N/A"]
    soil = get_soil(pincode)
    weather_summary = get_weather(lat_lon if lat_lon and lat_lon != ["N/A", "N/A"] else (11.0, 76.0), season)

    _ = generate_crop_suggestions(soil, season, weather_summary, budget)

    crops_text = ""
    if TXT_PATH.exists():
        try:
            crops_text = TXT_PATH.read_text(encoding="utf-8")
        except Exception:
            crops_text = ""
    if not crops_text:
        crops_text = ""

    crops = parse_crops_from_text(crops_text)
    if not crops and crops_text:
        crops = [{"name": "Recommendations", "explanation": [line for line in crops_text.splitlines() if line.strip()], "tips": []}]

    return render_template_string(RESULTS_HTML, lat_lon=lat_lon, soil=soil, weather=weather_summary, crops=crops, pincode=pincode)


@app.route("/download", methods=["GET"])
def download():
    if TXT_PATH.exists():
        return send_file(str(TXT_PATH), as_attachment=True, download_name="crop_suggestions.txt")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
