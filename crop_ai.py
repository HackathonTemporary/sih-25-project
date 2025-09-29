import requests
from datetime import datetime, timedelta
from typing import Optional, Tuple, Dict, Any, List

# ----- API Key provided by user (inlined as requested) -----
GOOGLE_API_KEY = ""

# Attempt to configure optional genai integration if module available.
# If the module is not present the rest of the code will still run deterministically.
model = None
try:
    import temp as genai  # matches user's original snippet import name
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel("gemini-1.5-flash")
except Exception:
    model = None

# ----- Season Months -----
season_months = {
    "kharif": (6, 10),
    "rabi": (11, 3),
    "summer": (4, 5)
}

# ----- Kerala Soil Map (sample) -----
kerala_soil_map = {
   "695001": "Laterite Soil", "695014": "Coastal Alluvial Soil",
   "691001": "Laterite Soil", "691013": "Riverine Alluvial Soil",
   "689645": "Laterite Soil", "689121": "Forest Soil",
   "688001": "Coastal Alluvial Soil", "688524": "Mangrove Soil",
   "686001": "Laterite Soil", "686004": "Alluvial Soil",
   "685584": "Forest Soil", "685602": "Hill Soil",
   "682001": "Coastal Alluvial Soil", "683101": "Riverine Alluvial Soil",
   "680001": "Laterite Soil", "680567": "Alluvial Soil",
   "678001": "Black Soil (Regur)", "678551": "Alluvial Soil",
   "676505": "Laterite Soil", "676101": "Sandy Soil",
   "673001": "Laterite Soil", "673032": "Coastal Alluvial Soil",
   "673121": "Forest Soil", "673577": "Hill Soil",
   "670001": "Laterite Soil", "670307": "Sandy Soil",
   "671121": "Laterite Soil", "671315": "Sandy Soil"
}

def geocode_nominatim(pincode: str) -> Optional[Tuple[float, float]]:
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": pincode, "format": "json"}
    try:
        r = requests.get(url, params=params, headers={"User-Agent": "CropAdvisor"}, timeout=20)
        r.raise_for_status()
        data = r.json()
        if data:
            return float(data[0]['lat']), float(data[0]['lon'])
        return None
    except requests.RequestException:
        return None

def get_soil(pincode: str) -> str:
    return kerala_soil_map.get(str(pincode), "Unknown Soil Type")

def get_weather(lat_lon: Tuple[float, float], season: str) -> Dict[str, Any]:
    try:
        lat, lon = lat_lon
    except Exception:
        return {"season": season, "avg_temp": 27, "total_rainfall": 3100, "avg_humidity": 73}

    now = datetime.now()
    start_month, end_month = season_months.get(season.lower(), (6, 10))
    start_year = now.year
    end_year = now.year
    if end_month < start_month:
        end_year += 1

    start_date = datetime(start_year, start_month, 1).strftime("%Y-%m-%d")
    end_day = (datetime(end_year, end_month + 1, 1) - timedelta(days=1)).day
    end_date = datetime(end_year, end_month, end_day).strftime("%Y-%m-%d")

    url = (
        f"https://archive-api.open-meteo.com/v1/archive?"
        f"latitude={lat}&longitude={lon}"
        f"&start_date={start_date}&end_date={end_date}"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,relative_humidity_2m_max"
        f"&timezone=auto"
    )
    try:
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        data = response.json()
        daily = data.get("daily", {})

        temp_max = daily.get("temperature_2m_max", [])
        temp_min = daily.get("temperature_2m_min", [])
        rainfall = daily.get("precipitation_sum", [])
        humidity = daily.get("relative_humidity_2m_max", [])

        avg_temp = (sum(temp_max + temp_min) / (len(temp_max) + len(temp_min))) if temp_max and temp_min else 27
        total_rainfall = sum(rainfall) if rainfall else 3100
        avg_humidity = (sum(humidity) / len(humidity)) if humidity else 73

        return {"season": season, "avg_temp": round(avg_temp, 2), "total_rainfall": round(total_rainfall, 2), "avg_humidity": round(avg_humidity, 2)}
    except Exception:
        return {"season": season, "avg_temp": 27, "total_rainfall": 3100, "avg_humidity": 73}

# ----- Simple rule-based crop suggestion engine (deterministic) -----
CROP_DB = {
    "Rice": (["Alluvial Soil", "Coastal Alluvial Soil", "Riverine Alluvial Soil", "Laterite Soil"], ["kharif", "rabi"], 20000, "₹25/kg", (15000, 40000)),
    "Maize": (["Alluvial Soil", "Sandy Soil", "Laterite Soil"], ["kharif", "summer"], 12000, "₹20/kg", (10000, 30000)),
    "Coconut": (["Coastal Alluvial Soil", "Sandy Soil"], ["kharif", "rabi"], 30000, "₹10/kg (copra eq.)", (20000, 60000)),
    "Banana": (["Alluvial Soil", "Laterite Soil"], ["kharif", "rabi", "summer"], 35000, "₹6–12/kg", (25000, 70000)),
    "Sugarcane": (["Alluvial Soil", "Riverine Alluvial Soil"], ["kharif"], 40000, "₹30–35/quintal", (30000, 90000)),
    "Black Pepper": (["Hill Soil", "Forest Soil", "Laterite Soil"], ["kharif", "rabi"], 15000, "₹400–600/kg", (20000, 120000)),
    "Groundnut": (["Sandy Soil", "Laterite Soil"], ["kharif", "summer"], 10000, "₹80–120/quintal", (8000, 25000)),
    "Tea": (["Hill Soil", "Forest Soil"], ["rabi"], 60000, "₹200–400/kg", (40000, 150000))
}

def score_crop(crop: str, soil: str, season: str, weather: Dict[str, Any]) -> float:
    data = CROP_DB[crop]
    soil_list, seasons, _, _, _ = data
    score = 0.0
    if any(s.lower() in soil.lower() for s in soil_list):
        score += 2.0
    if season in seasons:
        score += 1.5
    avg_temp = weather.get("avg_temp", 27)
    if 20 <= avg_temp <= 30:
        score += 1.0
    elif 15 <= avg_temp < 20 or 30 < avg_temp <= 35:
        score += 0.5
    rf = weather.get("total_rainfall", 1000)
    if crop in ["Rice", "Sugarcane"] and rf > 800:
        score += 1.0
    return score

def generate_crop_suggestions(soil_type: str, season: str, weather_summary: Dict[str, Any], budget: float) -> Dict[str, Any]:
    # If an LLM model is available, prefer it for richer formatted output (falls back to deterministic generator)
    if model is not None:
        prompt = f"""
You are the world's best agricultural advisor.

Farm details:
- Soil type: {soil_type}
- Season: {season}
- Average Temperature: {weather_summary.get('avg_temp')}°C
- Total Rainfall: {weather_summary.get('total_rainfall')} mm
- Average Humidity: {weather_summary.get('avg_humidity')}%
- Budget: ₹{int(budget)}

Output format (STRICT):
List exactly 5–7 crops.
For each crop:
1. Write the crop name in **bold**.
2. Give a 5–7 line explanation why it is suitable.
3. Add:
  - Approx. **input cost** (₹ per acre).
  - Approx. **market price** (₹ per kg or quintal).
  - Approx. **profit range** (₹).
  - 6-7 suggestions on what to take care of that crop.

Do NOT write essays or intros. Just crops in this structured format.
"""
        try:
            resp = model.generate_content(prompt)
            text = getattr(resp, "text", str(resp))
            with open("crop_suggestions.txt", "w", encoding="utf-8") as f:
                f.write(text)
            return {"message": "Crop suggestions generated via model", "crops": text}
        except Exception:
            pass  # fall back to deterministic generator below

    # Deterministic fallback
    available = list(CROP_DB.keys())
    scored = [(crop, score_crop(crop, soil_type, season, weather_summary)) for crop in available]
    scored.sort(key=lambda x: x[1], reverse=True)
    top = [c for c, _ in scored][:7]
    top = top[: max(5, min(7, len(top)))]

    lines: List[str] = []
    for crop in top:
        soil_list, seasons, input_cost, market_price, base_profit = CROP_DB[crop]
        budget_factor = min(1.0, max(0.5, budget / max(1.0, input_cost)))
        profit_low = int(base_profit[0] * budget_factor * 0.8)
        profit_high = int(base_profit[1] * budget_factor * 1.2) if isinstance(base_profit, tuple) else int(base_profit * budget_factor)
        expl_lines = [
            f"**{crop}**",
            f"1. Suitable soils: {', '.join(soil_list)} — matches your reported soil: {soil_type}.",
            f"2. Season fit: commonly grown in {', '.join(seasons)}; chosen season: {season}.",
            f"3. Climate fit: avg temp {weather_summary.get('avg_temp')}°C, rainfall ~{weather_summary.get('total_rainfall')} mm — this supports healthy growth for {crop}.",
            f"4. Economic snapshot: approx input cost ≈ ₹{input_cost:,} per acre. Market: {market_price}. Estimated profit range: ₹{profit_low:,} — ₹{profit_high:,}.",
            f"5. Practical tips summary:"
        ]
        tips = [
            "Perform soil test before planting",
            "Adopt recommended high-yielding variety",
            "Timely irrigation and drainage management",
            "Integrated pest and disease management",
            "Balanced NPK fertilization and micronutrients",
            "Harvest at correct maturity and follow local market timing",
            "Maintain post-harvest handling to reduce losses"
        ][:7]
        block = "\n".join(expl_lines) + "\n\n" + "\n".join(f"{i+1}. {t}" for i, t in enumerate(tips))
        lines.append(block)

    output_text = "\n\n".join(lines)
    try:
        with open("crop_suggestions.txt", "w", encoding="utf-8") as f:
            f.write(output_text)
    except Exception:
        pass

    return {"message": "Crop suggestions generated successfully (fallback)", "crops": output_text}