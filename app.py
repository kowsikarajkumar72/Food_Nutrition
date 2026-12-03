import os
import json
import base64
import uuid
import html
import time
from io import BytesIO
from pathlib import Path
from datetime import datetime, date, timedelta, timezone
from zoneinfo import ZoneInfo

import streamlit as st
import pandas as pd
from PIL import Image
from dotenv import load_dotenv
from google import genai

# -------------------- App setup --------------------
st.set_page_config(
    page_title="Food Nutrition | Eat with insight",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"
JOURNAL_FILE = DATA_DIR / "food_journal.json"
IST = ZoneInfo("Asia/Kolkata")
DATA_DIR.mkdir(exist_ok=True)

load_dotenv(APP_DIR / ".env")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"
# Optional backup model ID configured by the user in .env.
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"
HERO_IMAGE_URL = (
    "https://images.unsplash.com/photo-1546069901-ba9599a7e63c"
    "?auto=format&fit=crop&w=1400&q=85"
)

NUTRIENTS = [
    ("Calories", "calories_kcal", "kcal"),
    ("Carbohydrates", "carbs_g", "g"),
    ("Protein", "protein_g", "g"),
    ("Fiber", "fiber_g", "g"),
    ("Total sugar", "total_sugar_g", "g"),
    ("Added sugar", "added_sugar_g", "g"),
]

# -------------------- Styling --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
:root {
  --cream:#F7F1E8; --paper:#FFFCF7; --sand:#E9D8C5;
  --terra:#B76545; --terra-dark:#914B34; --ink:#352821;
  --muted:#76665B; --line:#E7D8C9;
}
.stApp { background:var(--cream); color:var(--ink); font-family:'DM Sans',sans-serif; }
[data-testid="stHeader"] { background:transparent; }
.block-container { max-width:1440px; padding-top:1.8rem; padding-bottom:3rem; }
h1,h2,h3 { color:var(--ink)!important; letter-spacing:-.035em; }
p { color:var(--muted); line-height:1.65; }
[data-testid="stSidebar"] { background:#EAD9C7; border-right:1px solid #DCC7B2; }
[data-testid="stSidebar"] > div:first-child { padding-top:1.25rem; }
[data-testid="stSidebar"] h1 { font-family:'Playfair Display',serif!important; font-size:1.5rem!important; }
[data-testid="stSidebar"] p { color:#6F5B4E!important; }
.stButton > button {
  background:var(--terra)!important; color:#fff!important;
  border:1px solid var(--terra)!important; border-radius:13px!important;
  min-height:47px; padding:.7rem 1.1rem!important; font-weight:700!important;
  box-shadow:0 5px 14px rgba(145,75,52,.13);
}
.stButton > button:hover { background:var(--terra-dark)!important; border-color:var(--terra-dark)!important; }
.stButton > button p,.stButton > button span { color:#fff!important; }
[data-testid="stMetric"] {
  background:var(--paper); border:1px solid var(--line);
  border-radius:17px; padding:1rem 1.1rem;
}
[data-testid="stMetricLabel"] p { color:var(--muted)!important; font-size:.86rem!important; }
[data-testid="stMetricValue"] { color:var(--ink)!important; font-weight:700; }
[data-testid="stProgressBar"] > div > div { background:var(--terra)!important; }
hr { border-color:var(--line)!important; }
.small-label { color:var(--terra-dark); font-size:.75rem; letter-spacing:.15em; font-weight:700; text-transform:uppercase; }
.hero {
  background:linear-gradient(120deg,#FFF9F1 0%,#F1DFCC 100%);
  border:1px solid #DCE6D8; border-radius:28px; padding:2.2rem 2.4rem;
  min-height:360px; overflow:hidden;
}
.hero h1 { font-family:'Playfair Display',serif!important; font-size:clamp(2.35rem,4vw,4rem)!important; line-height:1.08!important; margin:.75rem 0 1rem!important; }
.hero p { font-size:1.05rem; max-width:560px; }
.hero-note { display:inline-block; background:rgba(255,255,255,.72); color:#6E4A38; border:1px solid #E5CDB5; border-radius:999px; padding:.5rem .9rem; font-size:.82rem; font-weight:700; }
.hero-photo { border-radius:24px; border:8px solid #FFFCF7; box-shadow:0 16px 34px rgba(88,57,38,.16); overflow:hidden; }
.section-title { font-family:'Playfair Display',serif!important; font-size:1.8rem; font-weight:700; color:var(--ink); margin-bottom:.25rem; }
.section-subtitle { color:var(--muted); margin-bottom:1.2rem; }
.feature-card { background:var(--paper); border:1px solid var(--line); border-radius:20px; padding:1.35rem; min-height:190px; box-shadow:0 8px 22px rgba(77,52,35,.04); }
.feature-icon { width:48px; height:48px; border-radius:15px; background:#F3E2D2; display:flex; align-items:center; justify-content:center; font-size:1.55rem; margin-bottom:1rem; }
.feature-card h3 { font-size:1.1rem; margin:0 0 .5rem; }
.feature-card p { font-size:.92rem; margin:0; }
.quote-strip { background:#3D2E26; color:#F8F8EF; border-radius:20px; padding:1.25rem 1.5rem; margin:1.2rem 0; }
.quote-strip strong { color:#F8F8EF; font-family:'Playfair Display',serif; font-size:1.15rem; }
.quote-strip span { color:#E5CDB5; font-size:.86rem; }
.analysis-banner { background:linear-gradient(115deg,#FFFCF7 0%,#E8EFE3 100%); border:1px solid #DCE6D8; border-radius:26px; padding:1.8rem 2rem; margin:.2rem 0 1.35rem; }
.analysis-banner h1 { font-family:'Playfair Display',serif!important; font-size:clamp(2rem,3.5vw,3.2rem)!important; line-height:1.1!important; margin:.4rem 0 .65rem!important; }
.analysis-banner p { max-width:720px; margin:0; }
.food-tags { display:flex; flex-wrap:wrap; gap:9px; margin-top:1.1rem; }
.food-tags span { background:rgba(255,255,255,.75); border:1px solid #E6CDB8; border-radius:30px; padding:7px 13px; color:#74432F; font-size:.8rem; font-weight:700; }
.panel { background:var(--paper); border:1px solid var(--line); border-radius:22px; padding:1.2rem; box-shadow:0 7px 22px rgba(87,55,35,.04); }
.preview-empty { min-height:260px; border:1.5px dashed #B9CBB5; border-radius:18px; background:#F1F4EA; display:flex; flex-direction:column; align-items:center; justify-content:center; text-align:center; padding:1rem; color:#76665B; }
.preview-empty .big-icon { font-size:3.2rem; }
.result-title { font-family:'Playfair Display',serif; font-size:1.85rem; font-weight:700; color:#352821; margin:1.7rem 0 .9rem; }
.insight-card { border-radius:21px; padding:1.25rem; min-height:145px; border:1px solid #E8D5C3; box-shadow:0 7px 22px rgba(87,55,35,.06); }
.insight-card.food { background:linear-gradient(145deg,#FFF9F1,#F4E0CB); }
.insight-card.kind { background:linear-gradient(145deg,#FFF8EF,#F9E5D5); }
.insight-card.method { background:linear-gradient(145deg,#FFF9F1,#F6E8D9); }
.recognized-food-card { background:linear-gradient(145deg,#FFFCF7,#F6E8D9); border:1px solid #E8D5C3; border-radius:20px; padding:1.15rem; min-height:150px; box-shadow:0 7px 20px rgba(87,55,35,.05); }
.recognized-food-card .food-emoji { font-size:1.6rem; margin-bottom:.4rem; }
.recognized-food-card .food-name { color:#352821; font-size:1.15rem; font-weight:700; line-height:1.35; overflow-wrap:anywhere; }
.recognized-food-card .food-meta { color:#58745B; font-size:.78rem; font-weight:600; margin-top:.65rem; line-height:1.55; }
.insight-label { font-size:.72rem; font-weight:700; letter-spacing:.11em; color:#58745B; margin-bottom:.75rem; }
.insight-value { font-size:1.25rem; line-height:1.4; font-weight:700; color:#352821; overflow-wrap:anywhere; }
.food-row { background:var(--paper); border:1px solid var(--line); border-radius:17px; padding:1rem 1.1rem; margin:.5rem 0; }
.nutrient-card { background:var(--paper); border:1px solid var(--line); border-radius:18px; padding:1rem; }
.nutrient-card .label { color:var(--muted); font-size:.8rem; font-weight:700; }
.nutrient-card .value { color:var(--ink); font-size:1.65rem; font-weight:700; }
.journal-card { background:var(--paper); border:1px solid var(--line); border-radius:18px; padding:1rem; margin:.7rem 0; }
.muted-note { background:#F0E5D9; color:#745D4D; padding:12px 16px; border-radius:14px; font-size:.85rem; }
.food-breakdown-card { background:var(--paper); border:1px solid var(--line); border-radius:20px; padding:1.1rem; margin:.65rem 0; box-shadow:0 7px 20px rgba(87,55,35,.045); }
.food-breakdown-card .food-breakdown-name { color:var(--ink); font-size:1.08rem; font-weight:700; margin-bottom:.2rem; }
.food-breakdown-card .food-breakdown-meta { color:var(--muted); font-size:.8rem; margin-bottom:.9rem; }
.food-breakdown-card .food-breakdown-kcal { color:var(--terra-dark); font-size:1.5rem; font-weight:700; }
.tracker-intro { background:linear-gradient(120deg,#FFF9F1,#F1DFCC); border:1px solid #DCE6D8; border-radius:22px; padding:1.3rem 1.5rem; margin:.4rem 0 1.2rem; }
.tracker-intro strong { color:var(--ink); font-family:'Playfair Display',serif; font-size:1.25rem; }

.wellness-header { background:linear-gradient(120deg,#FFF9F1 0%,#F1DFCC 100%); border:1px solid #DCE6D8; border-radius:26px; padding:1.6rem 1.9rem; margin:.2rem 0 1.2rem; }
.wellness-header h1 { font-family:'Playfair Display',serif!important; font-size:clamp(2rem,3.2vw,3rem)!important; margin:.35rem 0 .4rem!important; }
.wellness-header p { margin:0; max-width:700px; }
.wellness-card { background:#FFFCF7; border:1px solid #E7D8C9; border-radius:20px; padding:1.15rem 1.25rem; min-height:132px; box-shadow:0 8px 22px rgba(88,57,38,.06); }
.wellness-card .eyebrow { color:#76665B; font-size:.76rem; font-weight:700; letter-spacing:.09em; text-transform:uppercase; }
.wellness-card .number { color:#352821; font-size:1.85rem; font-weight:700; margin:.35rem 0 .1rem; }
.wellness-card .hint { color:#76665B; font-size:.8rem; }
.wellness-panel { background:#FFFCF7; border:1px solid #E7D8C9; border-radius:22px; padding:1.25rem; box-shadow:0 8px 22px rgba(87,55,35,.05); min-height:100%; }
.wellness-panel h3 { font-family:'Playfair Display',serif!important; font-size:1.25rem!important; margin:.1rem 0 .8rem!important; }
.wellness-insight { background:linear-gradient(125deg,#F4E0CB,#FFF9F1); border:1px solid #E7D4C1; border-radius:22px; padding:1.35rem 1.5rem; color:#3D2E26; }
.wellness-insight strong { color:#3D2E26; font-family:'Playfair Display',serif; font-size:1.2rem; }

@media(max-width:800px) { .hero{padding:1.4rem;} .analysis-banner{padding:1.3rem;} }
</style>
""", unsafe_allow_html=True)

# -------------------- Helpers --------------------
def load_journal():
    if not JOURNAL_FILE.exists():
        return []
    try:
        return json.loads(JOURNAL_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

def save_journal(entries):
    JOURNAL_FILE.write_text(
        json.dumps(entries, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

@st.cache_resource(show_spinner=False)
def _cached_client(api_key):
    return genai.Client(api_key=api_key)


def get_client():
    key = os.getenv("GEMINI_API_KEY", "").strip()
    if not key:
        raise ValueError("GEMINI_API_KEY is missing. Add it to the .env file in this project folder.")
    return _cached_client(key)


def generate_with_retry(client, **request):
    """Retry 503 overload errors, then optionally try a configured backup model."""
    delays = (2, 4, 8)

    def call_model(model_request):
        for attempt in range(len(delays) + 1):
            try:
                return client.models.generate_content(**model_request)
            except Exception as error:
                message = str(error).lower()
                status = getattr(error, "code", None) or getattr(error, "status_code", None)
                overloaded = (
                    status == 503 or "503" in message
                    or "unavailable" in message or "high demand" in message
                )
                if not overloaded:
                    raise
                if attempt == len(delays):
                    raise
                time.sleep(delays[attempt])

    try:
        return call_model(request)
    except Exception as primary_error:
        message = str(primary_error).lower()
        status = getattr(primary_error, "code", None) or getattr(primary_error, "status_code", None)
        overloaded = (
            status == 503 or "503" in message
            or "unavailable" in message or "high demand" in message
        )
        fallback = GEMINI_FALLBACK_MODEL
        if overloaded and fallback and fallback != request.get("model"):
            fallback_request = dict(request)
            fallback_request["model"] = fallback
            try:
                return call_model(fallback_request)
            except Exception as fallback_error:
                fallback_message = str(fallback_error).lower()
                fallback_status = (
                    getattr(fallback_error, "code", None)
                    or getattr(fallback_error, "status_code", None)
                )
                fallback_overloaded = (
                    fallback_status == 503 or "503" in fallback_message
                    or "unavailable" in fallback_message or "high demand" in fallback_message
                )
                if fallback_overloaded:
                    raise RuntimeError(
                        "Gemini's primary and backup models are temporarily overloaded. "
                        "Please try again later or choose another model ID available in Google AI Studio."
                    ) from fallback_error
                raise
        if overloaded:
            raise RuntimeError(
                "Gemini is temporarily overloaded (503). Automatic retries finished. "
                "To enable a backup, set GEMINI_FALLBACK_MODEL in your .env to another model "
                "available to your API key. Otherwise, wait and retry."
            ) from primary_error
        raise


def safe_num(value, default=0.0):
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        return default

def pretty_num(value, digits=1):
    value = safe_num(value)
    return f"{value:,.{digits}f}".rstrip("0").rstrip(".") if value % 1 else f"{value:,.0f}"

def compact_image_data(image, max_width=850):
    image = image.convert("RGB")
    if image.width > max_width:
        new_height = int(image.height * max_width / image.width)
        image = image.resize((max_width, new_height))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=78, optimize=True)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")

def entry_local_datetime(entry):
    """Return a saved meal timestamp in India Standard Time."""
    created = str(entry.get("created_at", "")).strip()
    if created:
        try:
            saved_time = datetime.fromisoformat(created)
            # Older timestamps without timezone info came from the cloud server (UTC).
            if saved_time.tzinfo is None:
                saved_time = saved_time.replace(tzinfo=timezone.utc)
            return saved_time.astimezone(IST)
        except ValueError:
            pass

    saved_date = str(entry.get("date", "")).strip()
    if saved_date:
        try:
            return datetime.combine(date.fromisoformat(saved_date), datetime.min.time(), tzinfo=IST)
        except ValueError:
            pass
    return None


def entry_local_date(entry):
    local_time = entry_local_datetime(entry)
    return local_time.date().isoformat() if local_time else str(entry.get("date", ""))


def get_today_entries(entries):
    today = datetime.now(IST).date().isoformat()
    return [entry for entry in entries if entry_local_date(entry) == today]

def sum_nutrients(items):
    totals = {key: 0.0 for _, key, _ in NUTRIENTS}
    for item in items:
        for _, key, _ in NUTRIENTS:
            totals[key] += safe_num(item.get(key))
    return totals

def quote_block(quote, attribution="A little reminder for your day"):
    st.markdown(
        f'<div class="quote-strip"><strong>“{quote}”</strong><br><span>{attribution}</span></div>',
        unsafe_allow_html=True,
    )

def go(page):
    st.session_state.page = page

def parse_json_response(response):
    text = response.text or ""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Recover if the model unexpectedly wraps JSON in markdown.
        match = __import__("re").search(r"\{.*\}", text, flags=__import__("re").S)
        if match:
            return json.loads(match.group(0))
        raise ValueError("Gemini returned an unreadable response. Please try again.")

def recognize_food(image):
    client = get_client()
    # Smaller image payload reduces upload and vision processing time.
    image = image.convert("RGB")
    image.thumbnail((768, 768), Image.Resampling.LANCZOS)
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "confidence": {"type": "string", "enum": ["clear", "uncertain"]},
                        "category": {"type": "string", "enum": ["Regular meal", "Junk / fast food"]},
                        "cooking_method": {"type": "string"},
                        "estimated_weight_g": {"type": "integer"},
                        "portion_description": {"type": "string"},
                    },
                    "required": ["name", "confidence", "category", "cooking_method", "estimated_weight_g", "portion_description"],
                },
            }
        },
        "required": ["items"],
    }
    prompt = """
Look carefully at the uploaded food photo. Identify every distinct visible food item that can reasonably be recognized.
Do not identify plates, cutlery, or decorations as food.
For each food:
- Use a common but specific food name. If you cannot distinguish similar foods (for example paneer vs chicken, soya chunks vs mutton, potato vs chicken), mark confidence as uncertain and use a cautious name.
- Classify neutrally as Regular meal or Junk / fast food. This is a broad food-style label, not a judgement about the person.
- Describe the likely cooking method using a short term such as steamed, boiled, baked, grilled, roasted, pan-fried, deep-fried, stir-fried, raw, or Cannot determine.
- Estimate edible portion weight in grams for the visible amount. Do not estimate the weight of the plate or container.
- Count visible pieces when possible and estimate total weight from the count. For example, one ordinary plain roti is usually about 30–60 g; do not assign 200–300 g to one roti unless it is visibly very large or multiple pieces are present.
- For rice, curry, dal and mixed dishes, estimate the visible edible volume conservatively; do not assume a full large serving bowl when only a small portion is visible.
- Keep portion description short and mention piece count when clear.
Return the structured result only. Do not calculate nutrition.
"""
    response = generate_with_retry(client,
        model=GEMINI_MODEL,
        contents=[prompt, image],
        config={
            "response_mime_type": "application/json",
            "response_json_schema": schema,
            "temperature": 0.1,
            "max_output_tokens": 900,
        },
    )
    data = parse_json_response(response)
    items = data.get("items", [])
    cleaned = []
    for item in items:
        name = str(item.get("name", "Food item")).strip() or "Food item"
        weight = int(max(1, min(5000, safe_num(item.get("estimated_weight_g"), 100))))
        category_text = str(item.get("category", "Regular meal")).strip().lower()
        category = "Junk / fast food" if "junk" in category_text or "fast" in category_text else "Regular meal"
        cleaned.append({
            "name": name,
            "confidence": "uncertain" if str(item.get("confidence", "")).lower() == "uncertain" else "clear",
            "category": category,
            "cooking_method": str(item.get("cooking_method", "Cannot determine")).strip() or "Cannot determine",
            "estimated_weight_g": weight,
            "portion_description": str(item.get("portion_description", "")).strip(),
        })
    if not cleaned:
        raise ValueError("No food items were recognized. Try a closer, clearer photo.")
    return cleaned

def estimate_nutrition(items):
    client = get_client()
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "calories_kcal": {"type": "number"},
                        "carbs_g": {"type": "number"},
                        "protein_g": {"type": "number"},
                        "fiber_g": {"type": "number"},
                        "total_sugar_g": {"type": "number"},
                        "added_sugar_g": {"type": "number"},
                        "nutrition_note": {"type": "string"},
                    },
                    "required": ["name", "calories_kcal", "carbs_g", "protein_g", "fiber_g", "total_sugar_g", "added_sugar_g", "nutrition_note"],
                },
            }
        },
        "required": ["items"],
    }
    lines = []
    for index, item in enumerate(items, start=1):
        lines.append(
            f"{index}. {item['name']}; edible portion {item['estimated_weight_g']} g; "
            f"likely cooking method: {item['cooking_method']}; category: {item['category']}."
        )
    prompt = """
Estimate nutrition for the confirmed foods and edible weights listed below.
Use typical food composition and typical preparation for the named food and cooking method.
For each food, first estimate a plausible nutrition profile per 100 g for that specific prepared food, then multiply by the listed edible weight / 100. Return totals for the entire stated portion.
Check that the result is plausible for the named food and portion. Do not confuse a single piece with a large multi-piece serving. Avoid extreme calories or macros unless the preparation clearly justifies them.
The image cannot reveal all hidden oil, sauces, or ingredients; use a reasonable typical estimate and briefly note major uncertainty.
Added sugar means sugar added during preparation, not naturally occurring sugar. Estimate conservatively; use 0 if the food normally has no added sugar.
Do not give health diagnosis or judge the eater.
Food portions:
""" + "\n".join(lines)
    response = generate_with_retry(client,
        model=GEMINI_MODEL,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_json_schema": schema,
            "temperature": 0.1,
            "max_output_tokens": 1200,
        },
    )
    data = parse_json_response(response)
    returned = data.get("items", [])
    result_items = []
    for index, source in enumerate(items):
        estimate = returned[index] if index < len(returned) else {}
        row = dict(source)
        for _, key, _ in NUTRIENTS:
            row[key] = round(safe_num(estimate.get(key)), 1)
        row["nutrition_note"] = str(estimate.get("nutrition_note", "")).strip()
        result_items.append(row)
    return result_items

def nutrient_totals(items):
    return sum_nutrients(items)

def render_nutrient_cards(totals):
    # Render every nutrient in balanced rows of three cards.
    for start in range(0, len(NUTRIENTS), 3):
        cols = st.columns(3, gap="medium")
        for col, (label, key, unit) in zip(cols, NUTRIENTS[start:start + 3]):
            with col:
                value = pretty_num(totals.get(key, 0), 1)
                st.markdown(
                    f'<div class="nutrient-card"><div class="label">{label}</div>'
                    f'<div class="value">{value}<span style="font-size:.85rem;font-weight:600"> {unit}</span></div></div>',
                    unsafe_allow_html=True,
                )

# -------------------- State --------------------
if "page" not in st.session_state:
    st.session_state.page = "Home"
if "recognized_items" not in st.session_state:
    st.session_state.recognized_items = []
if "nutrition_items" not in st.session_state:
    st.session_state.nutrition_items = []
if "analysis_image_b64" not in st.session_state:
    st.session_state.analysis_image_b64 = ""
if "analysis_filename" not in st.session_state:
    st.session_state.analysis_filename = ""
if "saved_analysis_id" not in st.session_state:
    st.session_state.saved_analysis_id = None
if "protein_goal_g" not in st.session_state:
    st.session_state.protein_goal_g = 75

journal = load_journal()

# -------------------- Sidebar --------------------
with st.sidebar:
    st.markdown("## 🍽️ Food Nutrition")
    st.caption("A little more insight in every meal.")
    st.markdown("---")
    st.markdown("**YOUR SPACE**")
    page_options = ["Home", "Analyze a meal", "Nutrition dashboard", "Daily calorie tracker", "Food journal"]
    st.radio("Navigation", page_options, key="page", label_visibility="collapsed")
    st.markdown("---")
    st.caption("EAT WELL · FEEL INFORMED")
    st.caption("🥑 🥗 🍓 🍞 🍲")

# -------------------- Home --------------------
if st.session_state.page == "Home":
    hero_left, hero_right = st.columns([1.08, .92], gap="large")
    with hero_left:
        st.markdown("""
        <div class="hero">
          <div class="small-label">🍽️ FOOD, MADE PERSONAL</div>
          <h1>See your food<br>in a new light. ✨</h1>
          <p>Get a clearer picture of what's on your plate with AI food recognition,
          portion estimates and simple nutrition insights.</p>
          <div class="hero-note">Your plate. Your choices. Your progress.</div>
        </div>
        """, unsafe_allow_html=True)
        st.write("")
        st.button("Start food analysis  →", type="primary", on_click=go, args=("Analyze a meal",), use_container_width=True)
    with hero_right:
        st.markdown('<div class="small-label">FRESH IDEAS, EVERYDAY FOOD</div>', unsafe_allow_html=True)
        st.image(HERO_IMAGE_URL, use_container_width=True)
        st.caption("Colorful food, simple insights, and a little inspiration.")

    quote_block("Good food is not just fuel. It is a moment to care for yourself.", "A little food-for-thought ✨")
    st.markdown('<div class="section-title">Make every meal count.</div>', unsafe_allow_html=True)
    st.markdown('<div class="section-subtitle">A thoughtful way to understand your everyday food—without making nutrition complicated.</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3, gap="medium")
    feature_data = [
        ("🔎", "Recognize your meal", "Upload a photo and let AI identify foods from many cuisines."),
        ("🥑", "Understand nutrition", "Explore six useful nutrition values in a clear, visual format."),
        ("📈", "Build your routine", "Save meals, view your daily summary, and follow protein progress."),
    ]
    for col, (icon, title, description) in zip([c1, c2, c3], feature_data):
        with col:
            st.markdown(
                f'<div class="feature-card"><div class="feature-icon">{icon}</div>'
                f'<h3>{title}</h3><p>{description}</p></div>',
                unsafe_allow_html=True,
            )
    st.write("")
    st.markdown("""
    <div class="quote-strip">
      <strong>“Eat well, feel well, live well.” 🌼</strong><br>
      <span>Small, thoughtful choices can add up over time.</span>
    </div>
    """, unsafe_allow_html=True)

# -------------------- Analyze meal --------------------
elif st.session_state.page == "Analyze a meal":
    st.markdown("""
    <div class="analysis-banner">
      <div class="small-label">🍴 AI FOOD RECOGNITION · YOUR MEAL, UNDERSTOOD</div>
      <h1>Let's decode your plate. 🥑</h1>
      <p>From comforting Indian meals to global favourites, discover what's on your plate with a little help from AI.</p>
      <div class="food-tags"><span>🥗 Food identity</span><span>🍳 Cooking style</span><span>✨ Nutrition insights</span></div>
    </div>
    """, unsafe_allow_html=True)

    upload_col, preview_col = st.columns([.95, 1.05], gap="large")
    with upload_col:
        with st.container(border=True):
            st.markdown("### 01 · Add your meal")
            st.write("Choose a clear photo showing the food you want to analyze.")
            uploaded_file = st.file_uploader("Upload a food photo", type=["jpg", "jpeg", "png"], key="meal_upload")
            st.caption("A top or slightly angled photo can help show portions more clearly.")
    with preview_col:
        with st.container(border=True):
            st.markdown("### 02 · Photo preview")
            if uploaded_file:
                image = Image.open(uploaded_file).convert("RGB")
                st.image(image, caption="Your plate · ready for analysis", use_container_width=True)
            else:
                st.markdown('<div class="preview-empty"><div class="big-icon">🍽️</div><strong>Your meal will appear here</strong><br><span>Upload a photo to begin</span></div>', unsafe_allow_html=True)

    if uploaded_file:
        image = Image.open(uploaded_file).convert("RGB")
        if st.button("✨ Identify my food", type="primary", use_container_width=True):
            try:
                with st.spinner("Gemini is looking carefully at your plate..."):
                    items = recognize_food(image)
                st.session_state.recognized_items = items
                st.session_state.nutrition_items = []
                st.session_state.analysis_image_b64 = compact_image_data(image)
                st.session_state.analysis_filename = uploaded_file.name
                st.session_state.saved_analysis_id = None
                st.success(f"{len(items)} food item(s) identified. Review the portions below.")
            except Exception as error:
                if "503" in str(error) or "overloaded" in str(error).lower():
                    st.warning("Gemini is temporarily overloaded. The app retried automatically; please wait a few minutes and try again.")
                else:
                    st.error("Food recognition couldn't complete. Check your Gemini API key, connection, and model access.")
                    st.caption(str(error))

    items = st.session_state.recognized_items
    if items:
        st.markdown('<div class="result-title">✨ Your plate at a glance</div>', unsafe_allow_html=True)
        food_cols = st.columns(3, gap="medium")
        for idx, item in enumerate(items):
            col = food_cols[idx % 3]
            safe_name = html.escape(str(item.get("name", "Food item")))
            safe_category = html.escape(str(item.get("category", "Regular meal")))
            safe_method = html.escape(str(item.get("cooking_method", "Cannot determine")))
            confidence_tag = " · Please confirm name" if item.get("confidence") == "uncertain" else ""
            with col:
                st.markdown(
                    f'<div class="recognized-food-card">'
                    f'<div class="food-emoji">🍴</div>'
                    f'<div class="food-name">{safe_name}</div>'
                    f'<div class="food-meta">🥗 {safe_category}<br>'
                    f'🍳 {safe_method}<br>⚖️ Approx. {int(item.get("estimated_weight_g", 100))} g'
                    f'{html.escape(confidence_tag)}</div></div>',
                    unsafe_allow_html=True,
                )

        st.markdown('<div class="result-title">Review your food portions</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-subtitle">Correct the food name if the AI seems unsure, and adjust the estimated edible weight.</div>', unsafe_allow_html=True)

        edited_items = []
        for idx, item in enumerate(items):
            uncertainty = item.get("confidence") == "uncertain"
            original_name = item.get("name", "Food")
            # Only foods Gemini marks uncertain get a name correction field.
            # Clear recognitions show their name as read-only and only expose weight.
            if uncertainty:
                with st.expander(f"⚠️ Please confirm food name · {original_name}", expanded=True):
                    st.warning("Gemini is unsure about this food. Confirm or correct its name before nutrition is calculated.")
                    corrected_name = st.text_input(
                        "Food name",
                        value=original_name,
                        key=f"correct_name_{idx}",
                        help="Example: change 'meat' to 'paneer' if that is what you ate.",
                    )
                    weight = st.number_input(
                        "Estimated edible portion (grams)", min_value=1, max_value=5000,
                        value=int(item.get("estimated_weight_g", 100)), step=10,
                        key=f"portion_weight_{idx}",
                    )
            else:
                corrected_name = original_name
                with st.container(border=True):
                    st.markdown(f"**{idx + 1:02d} · {original_name}**  <span style='color:#927967'>✓ AI recognition looks clear</span>", unsafe_allow_html=True)
                    weight = st.number_input(
                        "Estimated edible portion (grams)", min_value=1, max_value=5000,
                        value=int(item.get("estimated_weight_g", 100)), step=10,
                        key=f"portion_weight_{idx}",
                    )
            edited = dict(item)
            edited["name"] = corrected_name.strip() or original_name
            edited["estimated_weight_g"] = int(weight)
            edited_items.append(edited)

        if st.button("Calculate nutrition →", type="primary", use_container_width=True):
            try:
                with st.spinner("Estimating nutrition for your corrected foods and portions..."):
                    nutrition_items = estimate_nutrition(edited_items)
                st.session_state.nutrition_items = nutrition_items
                st.session_state.recognized_items = edited_items
                st.session_state.saved_analysis_id = None
                st.success("Nutrition estimates are ready.")
            except Exception as error:
                if "503" in str(error) or "overloaded" in str(error).lower():
                    st.warning("Gemini is temporarily overloaded. The app retried automatically; please wait a few minutes and try again.")
                else:
                    st.error("Nutrition estimation failed. Please check your Gemini API key and try again.")
                    st.caption(str(error))

    nutrition_items = st.session_state.nutrition_items
    if nutrition_items:
        st.markdown('<div class="result-title">✨ Your complete meal summary</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-subtitle">One clean summary for the whole plate. Detailed food-by-food nutrition cards are removed.</div>', unsafe_allow_html=True)

        totals = nutrient_totals(nutrition_items)
        render_nutrient_cards(totals)

        st.write("")

        st.markdown("### 📊 Meal nutrition profile")
        chart_data = pd.DataFrame({
            "Nutrient": ["Carbohydrates", "Protein", "Fiber", "Total sugar"],
            "Grams": [totals.get("carbs_g", 0), totals.get("protein_g", 0),
                     totals.get("fiber_g", 0), totals.get("total_sugar_g", 0)],
        })
        chart_spec = {
            "mark": {"type": "bar", "cornerRadiusEnd": 9, "color": "#B76545"},
            "encoding": {
                "y": {"field": "Nutrient", "type": "nominal", "sort": ["Carbohydrates", "Protein", "Fiber", "Total sugar"],
                      "axis": {"title": None, "labelColor": "#745D4D"}},
                "x": {"field": "Grams", "type": "quantitative", "axis": {"title": "grams", "gridColor": "#E7D8C9", "labelColor": "#76665B"}},
                "tooltip": [{"field": "Nutrient"}, {"field": "Grams", "format": ".1f"}],
            },
            "height": 210,
            "config": {"view": {"stroke": None}},
        }
        st.vega_lite_chart(chart_data, chart_spec, use_container_width=True)

        notes = [item.get("nutrition_note", "") for item in nutrition_items if item.get("nutrition_note")]
        if notes:
            st.markdown('<div class="muted-note">ℹ️ ' + " ".join(notes) + '</div>', unsafe_allow_html=True)

        categories = set(item.get("category", "") for item in nutrition_items)
        if "Junk / fast food" in categories:
            st.info("🍟 This meal includes food commonly classified as junk or fast food. You can still review its nutrition and portion as part of your overall eating pattern.")
        else:
            st.info("🥗 This meal is categorized as a regular meal based on the AI's broad food-style classification.")

        quote_block("A balanced plate is built one choice at a time.", "Your nutrition reminder 🌿")

        if st.session_state.saved_analysis_id:
            st.success("This meal is already saved in your Food Journal.")
        else:
            st.markdown("### 🕒 Choose a meal category before saving")
            meal_type = st.selectbox(
                "Meal category",
                ["Breakfast", "Lunch", "Snacks", "Dinner"],
                key="meal_category_to_save",
                help="This category is used for the meal-wise calorie distribution chart.",
            )
            save_meal_clicked = st.button("💾 Save this meal to Food Journal", type="primary", use_container_width=True)
            if save_meal_clicked:
                entry_id = str(uuid.uuid4())
                now = datetime.now(IST)
                entry = {
                    "id": entry_id,
                    "date": now.date().isoformat(),
                    "created_at": now.isoformat(timespec="seconds"),
                    "image_b64": st.session_state.analysis_image_b64,
                    "filename": st.session_state.analysis_filename,
                    "meal_type": meal_type,
                    "items": nutrition_items,
                    "totals": totals,
                }
                journal = load_journal()
                journal.insert(0, entry)
                save_journal(journal)
                st.session_state.saved_analysis_id = entry_id
                st.success("Saved! Your daily dashboard has been updated.")
                st.rerun()

# -------------------- Dashboard --------------------
elif st.session_state.page == "Nutrition dashboard":
    current_items = st.session_state.get("nutrition_items", [])
    st.markdown("""
    <div class="wellness-header">
      <div class="small-label">🌿 YOUR PERSONAL WELLNESS SPACE</div>
      <h1>A little nourishment, a lot of insight.</h1>
      <p>A calm, clear look at the nutrition in your latest meal. Every estimate is here to help you understand your plate.</p>
    </div>
    """, unsafe_allow_html=True)

    if not current_items:
        st.markdown(
            '<div class="preview-empty"><div class="big-icon">🥑</div>'
            '<strong>Your wellness dashboard is ready</strong><br>'
            '<span>Analyse a food image to see the latest meal nutrition charts and insights here.</span></div>',
            unsafe_allow_html=True,
        )
        st.button("Analyse a meal →", type="primary", on_click=go, args=("Analyze a meal",))
    else:
        current_totals = nutrient_totals(current_items)
        calories = safe_num(current_totals.get("calories_kcal", 0))
        protein = safe_num(current_totals.get("protein_g", 0))
        carbs = safe_num(current_totals.get("carbs_g", 0))
        fiber = safe_num(current_totals.get("fiber_g", 0))
        sugar = safe_num(current_totals.get("total_sugar_g", 0))
        meal_names = ", ".join(html.escape(str(item.get("name", "Food"))) for item in current_items)

        st.markdown(f"**Your latest plate:** {meal_names}")
        st.markdown("")
        # Compact hero metrics plus two charts make the dashboard analytical rather than card-heavy.
        hero_left, hero_right = st.columns([1.15, 1], gap="large")
        with hero_left:
            st.markdown(
                f'<div class="wellness-insight"><div class="small-label">LATEST MEAL · ESTIMATED ENERGY</div>'
                f'<div style="font-size:2.7rem;font-weight:800;line-height:1.15;color:#352821;margin:.5rem 0">'
                f'{pretty_num(calories)} <span style="font-size:1rem">kcal</span></div>'
                f'<div style="color:#76665B">{pretty_num(protein)} g protein · {pretty_num(carbs)} g carbohydrates</div>'
                f'</div>', unsafe_allow_html=True)
        with hero_right:
            macro_data = pd.DataFrame([
                {"Macro": "Carbohydrates", "Calories": max(0, carbs * 4)},
                {"Macro": "Protein", "Calories": max(0, protein * 4)},
                {"Macro": "Other energy", "Calories": max(0, calories - carbs * 4 - protein * 4)},
            ])
            macro_spec = {
                "mark": {"type": "arc", "innerRadius": 72, "outerRadius": 118, "stroke": "#FFFCF7", "strokeWidth": 3},
                "encoding": {
                    "theta": {"field": "Calories", "type": "quantitative"},
                    "color": {"field": "Macro", "type": "nominal",
                              "scale": {"range": ["#B76545", "#D9A47F", "#6E625B"]},
                              "legend": {"orient": "bottom", "title": None}},
                    "tooltip": [{"field": "Macro"}, {"field": "Calories", "format": ",.0f", "title": "Estimated kcal"}],
                },
                "height": 255,
                "view": {"stroke": None},
            }
            st.markdown("#### Energy composition")
            st.vega_lite_chart(macro_data, macro_spec, use_container_width=True)

        st.markdown("### 🌾 Nutrient balance")
        nutrient_chart = pd.DataFrame({
            "Nutrient": ["Carbohydrates", "Protein", "Fiber", "Total sugar", "Added sugar"],
            "Grams": [carbs, protein, fiber, sugar,
                      safe_num(current_totals.get("added_sugar_g", 0))],
        })
        nutrient_spec = {
            "mark": {"type": "bar", "cornerRadiusEnd": 10, "color": "#B76545"},
            "encoding": {
                "y": {"field": "Nutrient", "type": "nominal", "sort": ["Carbohydrates", "Protein", "Fiber", "Total sugar", "Added sugar"],
                      "axis": {"title": None, "labelColor": "#745D4D"}},
                "x": {"field": "Grams", "type": "quantitative", "axis": {"title": "grams", "gridColor": "#E7D8C9", "labelColor": "#76665B"}},
                "tooltip": [{"field": "Nutrient"}, {"field": "Grams", "format": ".1f"}],
            },
            "height": 245,
            "config": {"view": {"stroke": None}},
        }
        st.vega_lite_chart(nutrient_chart, nutrient_spec, use_container_width=True)

        protein_goal = safe_num(st.session_state.get("protein_goal_g", 75), 75)
        protein_progress = min(1.0, protein / max(1, protein_goal))
        st.markdown(
            f'<div class="wellness-insight"><strong>✨ A gentle nutrition note</strong><br>'
            f'Your latest meal provides <b>{pretty_num(protein)} g of protein</b>. '
            f'You have reached {round(protein_progress * 100)}% of your current {pretty_num(protein_goal)} g protein goal '
            f'with this meal. Keep building a varied, balanced plate throughout the day.</div>',
            unsafe_allow_html=True,
        )
        st.caption("Nutrition values are AI estimates. Portion size, hidden oil and recipe variations can affect the result.")

# -------------------- Daily calorie tracker --------------------
elif st.session_state.page == "Daily calorie tracker":
    st.markdown('<div class="small-label">🔥 YOUR DAILY ENERGY STORY</div>', unsafe_allow_html=True)
    st.title("Daily calorie tracker")
    st.write("Track the calories and protein from meals you save, and explore your progress over time.")
    if "daily_calorie_goal" not in st.session_state:
        st.session_state.daily_calorie_goal = 2000
    if "protein_goal_g" not in st.session_state:
        st.session_state.protein_goal_g = 75

    goal_col, protein_goal_col = st.columns(2, gap="medium")
    with goal_col:
        goal = st.number_input(
            "Daily calorie goal (kcal)", min_value=500, max_value=6000,
            value=int(st.session_state.daily_calorie_goal), step=50,
            key="daily_calorie_goal_page",
        )
        st.session_state.daily_calorie_goal = goal
    with protein_goal_col:
        protein_goal = st.number_input(
            "Daily protein goal (g)", min_value=10, max_value=300,
            value=int(st.session_state.protein_goal_g), step=5,
            key="daily_tracker_protein_goal",
        )
        st.session_state.protein_goal_g = protein_goal

    entries = load_journal()
    today_entries = get_today_entries(entries)
    today_items = [item for entry in today_entries for item in entry.get("items", [])]
    today_totals = nutrient_totals(today_items)
    consumed = safe_num(today_totals.get("calories_kcal", 0))
    protein_consumed = safe_num(today_totals.get("protein_g", 0))
    remaining = max(0, goal - consumed)
    over = max(0, consumed - goal)
    calorie_progress = min(1.0, consumed / max(1, goal))
    protein_progress = min(1.0, protein_consumed / max(1, protein_goal))

    st.markdown('<div class="tracker-intro"><strong>📅 Your progress today</strong><br><span>Only meals saved to your Food Journal count towards these totals.</span></div>', unsafe_allow_html=True)
    k1, k2, k3 = st.columns(3, gap="medium")
    k1.metric("🍽️ Calories consumed", f"{pretty_num(consumed)} kcal")
    k2.metric("🎯 Daily calorie goal", f"{pretty_num(goal)} kcal")
    k3.metric("✨ Calories remaining", f"{pretty_num(remaining)} kcal", delta=(f"{pretty_num(over)} kcal over" if over else None), delta_color="inverse")
    st.progress(calorie_progress, text=f"{round(calorie_progress * 100)}% of your daily calorie goal")

    p1, p2, p3 = st.columns(3, gap="medium")
    p1.metric("💪 Protein consumed", f"{pretty_num(protein_consumed)} g")
    p2.metric("🎯 Daily protein goal", f"{pretty_num(protein_goal)} g")
    p3.metric("🌿 Protein remaining", f"{pretty_num(max(0, protein_goal - protein_consumed))} g")
    st.progress(protein_progress, text=f"{round(protein_progress * 100)}% of your daily protein goal")
    quote_block("Nourish your day, one meal at a time.", "Your daily reminder 🍊")

    # Aggregate saved journal entries by date for both weekly trend charts.
    daily = {}
    for entry in entries:
        day = entry_local_date(entry)
        if not day:
            continue
        day_totals = entry.get("totals", {})
        if day not in daily:
            daily[day] = {"calories": 0.0, "protein": 0.0}
        daily[day]["calories"] += safe_num(day_totals.get("calories_kcal", 0))
        daily[day]["protein"] += safe_num(day_totals.get("protein_g", 0))

    today_ist = datetime.now(IST).date()
    recent_days = [(today_ist - timedelta(days=i)).isoformat() for i in range(6, -1, -1)]
    weekly_data = pd.DataFrame({
        "Date": pd.to_datetime(recent_days),
        "Calories": [daily.get(day, {}).get("calories", 0) for day in recent_days],
        "Protein": [daily.get(day, {}).get("protein", 0) for day in recent_days],
    })

    st.markdown("### 📈 Your weekly nutrition trends")
    chart_left, chart_right = st.columns(2, gap="large")
    with chart_left:
        st.markdown("#### 🔥 Weekly calorie trend")
        calorie_spec = {
            "mark": {"type": "area", "line": {"color": "#B76545", "strokeWidth": 3}, "point": {"filled": True, "color": "#914B34", "size": 65}, "opacity": 0.22},
            "encoding": {
                "x": {"field": "Date", "type": "temporal", "axis": {"title": None, "format": "%a", "labelAngle": 0}},
                "y": {"field": "Calories", "type": "quantitative", "axis": {"title": "kcal", "grid": True}},
                "tooltip": [{"field": "Date", "type": "temporal", "title": "Date", "format": "%d %b"}, {"field": "Calories", "type": "quantitative", "title": "Calories", "format": ",.0f"}],
            },
            "height": 260,
            "config": {"view": {"stroke": None}, "axis": {"labelColor": "#76665B", "titleColor": "#76665B", "gridColor": "#E7D8C9"}},
        }
        st.vega_lite_chart(weekly_data, calorie_spec, use_container_width=True)
    with chart_right:
        st.markdown("#### 💪 Weekly protein trend")
        protein_spec = {
            "mark": {"type": "line", "color": "#64866A", "strokeWidth": 3, "point": {"filled": True, "color": "#914B34", "size": 75}},
            "encoding": {
                "x": {"field": "Date", "type": "temporal", "axis": {"title": None, "format": "%a", "labelAngle": 0}},
                "y": {"field": "Protein", "type": "quantitative", "axis": {"title": "grams", "grid": True}},
                "tooltip": [{"field": "Date", "type": "temporal", "title": "Date", "format": "%d %b"}, {"field": "Protein", "type": "quantitative", "title": "Protein", "format": ",.1f"}],
            },
            "height": 260,
            "config": {"view": {"stroke": None}, "axis": {"labelColor": "#76665B", "titleColor": "#76665B", "gridColor": "#E7D8C9"}},
        }
        st.vega_lite_chart(weekly_data, protein_spec, use_container_width=True)

    st.markdown("### 🍱 Meal-wise calorie distribution")
    meal_totals = {}
    for entry in today_entries:
        # Older journal records without a category are grouped as Other.
        category = str(entry.get("meal_type") or "Other")
        if category not in ["Breakfast", "Lunch", "Snacks", "Dinner"]:
            category = "Other"
        meal_totals[category] = meal_totals.get(category, 0.0) + safe_num(entry.get("totals", {}).get("calories_kcal", 0))

    if meal_totals:
        meal_chart_data = pd.DataFrame([{"Meal": key, "Calories": value} for key, value in meal_totals.items()])
        meal_spec = {
            "mark": {"type": "arc", "innerRadius": 78, "outerRadius": 125, "stroke": "#FFFCF7", "strokeWidth": 3},
            "encoding": {
                "theta": {"field": "Calories", "type": "quantitative"},
                "color": {"field": "Meal", "type": "nominal", "scale": {"range": ["#B76545", "#D9A47F", "#B76545", "#C9A85C", "#927B9D"]}, "legend": {"orient": "bottom", "title": None}},
                "tooltip": [{"field": "Meal", "type": "nominal"}, {"field": "Calories", "type": "quantitative", "format": ",.0f", "title": "Calories (kcal)"}],
            },
            "height": 300,
            "view": {"stroke": None},
        }
        st.vega_lite_chart(meal_chart_data, meal_spec, use_container_width=True)
    else:
        st.info("Save meals with a meal category to see your meal-wise calorie distribution.")

    if not today_entries:
        st.info("Your tracker starts when you save a meal to the Food Journal. Analysed but unsaved meals are not counted.")
    else:
        st.markdown("### 🧾 Meals counted today")
        for entry in today_entries:
            food_names = ", ".join(item.get("name", "Food") for item in entry.get("items", []))
            kcal = safe_num(entry.get("totals", {}).get("calories_kcal", 0))
            protein_value = safe_num(entry.get("totals", {}).get("protein_g", 0))
            meal_label = entry.get("meal_type") or "Other"
            st.markdown(f"- **{meal_label} · {pretty_num(kcal)} kcal · {pretty_num(protein_value)} g protein** — {food_names}")

# -------------------- Food journal --------------------
elif st.session_state.page == "Food journal":
    st.markdown('<div class="small-label">📔 YOUR MEAL MEMORIES</div>', unsafe_allow_html=True)
    st.title("Food journal")
    st.write("Your saved meals, all in one place.")
    entries = load_journal()
    if not entries:
        st.markdown('<div class="preview-empty"><div class="big-icon">📔</div><strong>Your food journal is waiting</strong><br><span>Analyze and save your first meal to see it here.</span></div>', unsafe_allow_html=True)
    else:
        for entry in entries:
            local_time = entry_local_datetime(entry)
            display_time = (
                local_time.strftime("%d %b %Y · %I:%M %p")
                if local_time else entry.get("date", "Saved meal")
            )
            totals = entry.get("totals", {})
            with st.container(border=True):
                left, right = st.columns([.22, .78], gap="medium")
                with left:
                    image_data = entry.get("image_b64", "")
                    if image_data:
                        try:
                            st.image(Image.open(BytesIO(base64.b64decode(image_data))), use_container_width=True)
                        except Exception:
                            st.markdown("🍽️")
                    else:
                        st.markdown("🍽️")
                with right:
                    st.markdown(f"### 🍽️ {html.escape(str(entry.get('meal_type') or 'Other'))} · {display_time}")
                    st.write(" · ".join(item.get("name", "Food") for item in entry.get("items", [])))
                    st.caption(
                        f"{pretty_num(totals.get('calories_kcal',0))} kcal  ·  "
                        f"{pretty_num(totals.get('protein_g',0))} g protein  ·  "
                        f"{len(entry.get('items',[]))} food item(s)"
                    )
                    delete_key = f"delete_{entry.get('id','')}"
                    if st.button("🗑️ Delete this meal", key=delete_key):
                        remaining_entries = [x for x in load_journal() if x.get("id") != entry.get("id")]
                        save_journal(remaining_entries)
                        st.rerun()

# -------------------- Footer --------------------
st.markdown('<div style="text-align:center;color:#8B796C;font-size:.78rem;padding-top:1.4rem;">Eat well · Feel informed · Food Nutrition</div>', unsafe_allow_html=True)
