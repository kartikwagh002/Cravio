import os
import sqlite3
import random
from datetime import datetime

import pandas as pd
import requests
import streamlit as st
from werkzeug.security import generate_password_hash, check_password_hash

# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="Cravio AI",
    page_icon="🍽️",
    layout="centered"
)

# =========================================================
# STYLING
# =========================================================
st.markdown("""
<style>
.stApp {
    background: linear-gradient(180deg, #0f172a, #111827);
    color: white;
}

.block-container {
    padding-top: 1.2rem;
    padding-bottom: 2rem;
    max-width: 980px;
}

h1, h2, h3, h4, h5, h6, p, label, div, span {
    color: white !important;
}

[data-testid="stMetric"] {
    background-color: #1f2937;
    border: 1px solid #374151;
    padding: 12px;
    border-radius: 16px;
    text-align: center;
}

[data-testid="stMetricLabel"] {
    color: #d1d5db !important;
}

[data-testid="stMetricValue"] {
    color: #ffffff !important;
}

.stButton > button {
    background: linear-gradient(90deg, #f59e0b, #f97316);
    color: white;
    border: none;
    border-radius: 12px;
    height: 3rem;
    font-weight: 700;
    width: 100%;
}

.stButton > button:hover {
    background: linear-gradient(90deg, #f97316, #ea580c);
    color: white;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #1f2937;
    border: 1px solid #374151;
    border-radius: 16px;
    padding: 12px;
}

.stAlert {
    border-radius: 14px;
}

a {
    color: #fbbf24 !important;
    text-decoration: none !important;
    font-weight: 600;
}

a:hover {
    color: #f59e0b !important;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# DATABASE
# =========================================================
DB_NAME = "cravio.db"

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS food_history (
        history_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        food_name TEXT NOT NULL,
        meal_time TEXT,
        veg_type TEXT,
        cuisine TEXT,
        mood TEXT,
        spice_level TEXT,
        health_type TEXT,
        min_price REAL,
        max_price REAL,
        food_zone TEXT,
        action_type TEXT NOT NULL,
        created_at TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )
    """)

    conn.commit()
    conn.close()

init_db()

# =========================================================
# DATA LOADING
# =========================================================
REQUIRED_COLUMNS = {
    "food_name", "meal_time", "veg_type", "cuisine", "mood",
    "spice_level", "health_type", "min_price", "max_price", "food_zone"
}

@st.cache_data
def load_data():
    df = pd.read_csv("foods.csv")
    df.columns = [c.strip().lower() for c in df.columns]

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(f"foods.csv is missing columns: {', '.join(sorted(missing))}")

    text_cols = [
        "food_name", "meal_time", "veg_type", "cuisine",
        "mood", "spice_level", "health_type", "food_zone"
    ]
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()

    df["min_price"] = pd.to_numeric(df["min_price"], errors="coerce")
    df["max_price"] = pd.to_numeric(df["max_price"], errors="coerce")
    df = df.dropna(subset=["food_name", "min_price", "max_price"])
    df = df[df["min_price"] <= df["max_price"]]
    df = df.drop_duplicates(subset=["food_name", "meal_time", "veg_type", "food_zone"])

    return df.reset_index(drop=True)

# =========================================================
# SESSION
# =========================================================
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "username" not in st.session_state:
    st.session_state.username = None
if "last_results" not in st.session_state:
    st.session_state.last_results = None
if "last_action" not in st.session_state:
    st.session_state.last_action = None

# =========================================================
# AUTH FUNCTIONS
# =========================================================
def register_user(username, email, password):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO users (username, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            username.strip(),
            email.strip().lower(),
            generate_password_hash(password),
            datetime.now().isoformat()
        ))
        conn.commit()
        return True, "Account created successfully."
    except sqlite3.IntegrityError:
        return False, "Username or email already exists."
    finally:
        conn.close()

def login_user(username_or_email, password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM users
        WHERE username = ? OR email = ?
    """, (username_or_email.strip(), username_or_email.strip().lower()))
    user = cur.fetchone()
    conn.close()

    if user and check_password_hash(user["password_hash"], password):
        return True, user
    return False, None

def logout_user():
    st.session_state.user_id = None
    st.session_state.username = None
    st.session_state.last_results = None
    st.session_state.last_action = None

# =========================================================
# HISTORY FUNCTIONS
# =========================================================
def save_history(user_id, row, action_type="viewed"):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO food_history (
            user_id, food_name, meal_time, veg_type, cuisine, mood,
            spice_level, health_type, min_price, max_price, food_zone,
            action_type, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        row["food_name"],
        row["meal_time"],
        row["veg_type"],
        row["cuisine"],
        row["mood"],
        row["spice_level"],
        row["health_type"],
        float(row["min_price"]),
        float(row["max_price"]),
        row["food_zone"],
        action_type,
        datetime.now().isoformat()
    ))
    conn.commit()
    conn.close()

def get_user_history(user_id, limit=50):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT * FROM food_history
        WHERE user_id = ?
        ORDER BY history_id DESC
        LIMIT ?
    """, (user_id, limit))
    rows = cur.fetchall()
    conn.close()
    return rows

# =========================================================
# GOOGLE PLACES API
# =========================================================
def get_google_places_api_key():
    key = None
    try:
        key = st.secrets.get("GOOGLE_PLACES_API_KEY", None)
    except Exception:
        key = None

    if not key:
        key = os.getenv("GOOGLE_PLACES_API_KEY", None)
    return key

def search_restaurants_google(food_name, area):
    api_key = get_google_places_api_key()
    if not api_key:
        return {"ok": False, "error": "Google Places API key not found."}

    query = f"{food_name} restaurant in {area}, Pune"

    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.rating,places.googleMapsUri,places.priceLevel"
    }
    payload = {
        "textQuery": query,
        "maxResultCount": 5
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        response.raise_for_status()
        data = response.json()
        places = data.get("places", [])
        return {"ok": True, "places": places, "query": query}
    except requests.RequestException as e:
        return {"ok": False, "error": str(e)}

# =========================================================
# HELPERS
# =========================================================
def get_food_emoji(food_name: str) -> str:
    name = str(food_name).lower()

    if "pizza" in name:
        return "🍕"
    if "burger" in name:
        return "🍔"
    if "biryani" in name:
        return "🍛"
    if "dosa" in name:
        return "🥞"
    if "idli" in name:
        return "🍘"
    if "sandwich" in name:
        return "🥪"
    if "roll" in name or "wrap" in name:
        return "🌯"
    if "salad" in name:
        return "🥗"
    if "momos" in name:
        return "🥟"
    if "poha" in name or "upma" in name or "khichdi" in name:
        return "🥣"
    if "pav" in name:
        return "🍞"
    if "chicken" in name:
        return "🍗"
    if "fish" in name:
        return "🐟"
    if "thali" in name:
        return "🍱"
    if "fried rice" in name:
        return "🍚"
    if "coffee" in name:
        return "☕"
    if "omelette" in name or "egg" in name:
        return "🍳"
    if "fries" in name:
        return "🍟"
    if "pasta" in name:
        return "🍝"
    return "🍽️"

def build_reason(row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget):
    reasons = []

    if row["meal_time"] == meal_time:
        reasons.append("matches your meal time")
    if row["mood"] == mood:
        reasons.append("fits your mood")
    if row["spice_level"] == spice_level:
        reasons.append("matches your spice level")
    if row["health_type"] == health_type:
        reasons.append("matches your food type")
    if food_zone != "Any" and row["food_zone"] == food_zone:
        reasons.append("fits your food zone")
    if veg_type != "Both" and row["veg_type"] == veg_type:
        reasons.append("matches your food preference")
    if row["min_price"] <= budget <= row["max_price"]:
        reasons.append("fits your budget")

    return ", ".join(reasons) if reasons else "good overall match"

def budget_fit_label(row, budget):
    if row["min_price"] <= budget <= row["max_price"]:
        return "Perfect match"
    if budget < row["min_price"]:
        return "Slightly above budget"
    return "Affordable option"

def apply_filters(df, veg_type, food_zone):
    filtered = df.copy()
    if veg_type != "Both":
        filtered = filtered[filtered["veg_type"] == veg_type]
    if food_zone != "Any":
        filtered = filtered[filtered["food_zone"] == food_zone]
    return filtered

# =========================================================
# AI SCORING
# =========================================================
def get_preference_boosts(user_id):
    history = get_user_history(user_id, limit=100)
    boosts = {
        "cuisine": {},
        "mood": {},
        "veg_type": {},
        "food_zone": {},
        "health_type": {},
        "meal_time": {}
    }

    for item in history:
        weight = 1
        if item["action_type"] == "liked":
            weight = 3
        elif item["action_type"] == "saved":
            weight = 2

        for key in boosts.keys():
            value = item[key]
            if value:
                boosts[key][value] = boosts[key].get(value, 0) + weight

    return boosts

def score_foods(df, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget, user_id=None):
    df_copy = apply_filters(df, veg_type, food_zone).copy()

    if df_copy.empty:
        return df_copy

    df_copy["score"] = 0

    df_copy.loc[df_copy["meal_time"] == meal_time, "score"] += 4
    df_copy.loc[df_copy["mood"] == mood, "score"] += 3
    df_copy.loc[df_copy["spice_level"] == spice_level, "score"] += 2
    df_copy.loc[df_copy["health_type"] == health_type, "score"] += 3

    df_copy.loc[
        (df_copy["min_price"] <= budget) & (df_copy["max_price"] >= budget),
        "score"
    ] += 4

    avg_price = (df_copy["min_price"] + df_copy["max_price"]) / 2
    df_copy["budget_gap"] = (avg_price - budget).abs()
    df_copy.loc[df_copy["budget_gap"] <= 30, "score"] += 1

    if user_id:
        boosts = get_preference_boosts(user_id)
        for idx, row in df_copy.iterrows():
            ai_bonus = 0
            ai_bonus += boosts["cuisine"].get(row["cuisine"], 0)
            ai_bonus += boosts["mood"].get(row["mood"], 0)
            ai_bonus += boosts["veg_type"].get(row["veg_type"], 0)
            ai_bonus += boosts["food_zone"].get(row["food_zone"], 0)
            ai_bonus += boosts["health_type"].get(row["health_type"], 0)
            ai_bonus += boosts["meal_time"].get(row["meal_time"], 0)
            df_copy.at[idx, "score"] += min(ai_bonus, 8)

    df_copy["avg_price"] = avg_price

    return df_copy.sort_values(
        by=["score", "budget_gap", "min_price"],
        ascending=[False, True, True]
    ).reset_index(drop=True)

# =========================================================
# CARD RENDER
# =========================================================
def render_food_card(row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget, area, show_score=True):
    emoji = get_food_emoji(row["food_name"])
    reason_text = build_reason(row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget)
    fit = budget_fit_label(row, budget)

    rating = round(random.uniform(3.6, 4.8), 1)
    delivery_time = random.randint(20, 45)
    cost_for_two = int(row["max_price"] * 2)
    is_popular = (
        row["food_zone"] == "Local Street Food" or
        row["spice_level"] == "Spicy" or
        row["health_type"] == "Filling"
    )

    with st.container(border=True):
        st.markdown(f"### {emoji} {row['food_name']}")
        st.write(f"⭐ {rating}  •  ⏱ {delivery_time} mins  •  💸 ₹{cost_for_two} for two")

        if is_popular:
            st.markdown(
                "<span style='background-color:#f97316;padding:4px 10px;border-radius:10px;font-size:12px;'>🔥 Popular</span>",
                unsafe_allow_html=True
            )

        c1, c2 = st.columns(2)
        with c1:
            st.write(f"🍽️ **Meal:** {row['meal_time']}")
            st.write(f"🥗 **Type:** {row['veg_type']}")
            st.write(f"🍴 **Cuisine:** {row['cuisine']}")
            st.write(f"📍 **Zone:** {row['food_zone']}")
        with c2:
            st.write(f"😊 **Mood:** {row['mood']}")
            st.write(f"🌶️ **Spice:** {row['spice_level']}")
            st.write(f"⚕️ **Food Type:** {row['health_type']}")
            st.write(f"💰 **Price:** ₹{int(row['min_price'])} - ₹{int(row['max_price'])}")

        if show_score and "score" in row:
            st.write(f"💡 **Match Score:** {int(row['score'])}")

        st.write(f"✅ **Why this:** {reason_text}")
        st.write(f"📊 **Budget Fit:** {fit}")

        b1, b2, b3 = st.columns(3)

        with b1:
            if st.button(f"💾 Save {row['food_name']}", key=f"save_{row['food_name']}_{row.name}"):
                if st.session_state.user_id:
                    save_history(st.session_state.user_id, row, action_type="saved")
                    st.success(f"{row['food_name']} saved.")

        with b2:
            if st.button(f"❤️ Like {row['food_name']}", key=f"like_{row['food_name']}_{row.name}"):
                if st.session_state.user_id:
                    save_history(st.session_state.user_id, row, action_type="liked")
                    st.success(f"You liked {row['food_name']}.")

        with b3:
            if st.button(f"📍 Places for {row['food_name']}", key=f"places_{row['food_name']}_{row.name}"):
                if st.session_state.user_id:
                    places_result = search_restaurants_google(row["food_name"], area)

                    if places_result["ok"]:
                        st.info(f"Search: {places_result['query']}")
                        places = places_result["places"]

                        if places:
                            for place in places:
                                name = place.get("displayName", {}).get("text", "Unknown Place")
                                address = place.get("formattedAddress", "No address")
                                rating_val = place.get("rating", "N/A")
                                maps_url = place.get("googleMapsUri", "")
                                price_level = place.get("priceLevel", "N/A")

                                st.markdown(f"**{name}**")
                                st.write(f"📍 {address}")
                                st.write(f"⭐ Rating: {rating_val}")
                                st.write(f"💸 Price Level: {price_level}")
                                if maps_url:
                                    st.markdown(f"[Open in Google Maps]({maps_url})")
                                st.markdown("---")
                        else:
                            st.warning("No places found.")
                    else:
                        st.error(f"Places API error: {places_result['error']}")

# =========================================================
# LOAD DATA
# =========================================================
try:
    df = load_data()
except Exception as e:
    st.error(f"Could not load foods.csv: {e}")
    st.stop()

# =========================================================
# SIDEBAR AUTH
# =========================================================
with st.sidebar:
    st.title("👤 Account")

    if st.session_state.user_id:
        st.success(f"Logged in as {st.session_state.username}")
        if st.button("Logout"):
            logout_user()
            st.rerun()
    else:
        auth_tab = st.radio("Choose", ["Login", "Signup"])

        if auth_tab == "Login":
            login_name = st.text_input("Username or Email")
            login_password = st.text_input("Password", type="password")
            if st.button("Login"):
                ok, user = login_user(login_name, login_password)
                if ok:
                    st.session_state.user_id = user["user_id"]
                    st.session_state.username = user["username"]
                    st.success("Login successful.")
                    st.rerun()
                else:
                    st.error("Invalid username/email or password.")
        else:
            new_username = st.text_input("Username")
            new_email = st.text_input("Email")
            new_password = st.text_input("Password", type="password")
            if st.button("Create Account"):
                if not new_username or not new_email or not new_password:
                    st.warning("Please fill all fields.")
                else:
                    ok, msg = register_user(new_username, new_email, new_password)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)

    st.markdown("---")
    st.caption("Set GOOGLE_PLACES_API_KEY in Streamlit secrets or environment variables.")

# =========================================================
# FORCE LOGIN
# =========================================================
if not st.session_state.user_id:
    st.title("🍽️ Cravio AI")
    st.warning("🔐 Please login to use Cravio AI")
    st.markdown("""
    ### 🚫 Access Restricted

    You must login or create an account to:
    - 🍽️ Get food recommendations
    - 🤖 Use AI suggestions
    - 📍 Find restaurants
    - ❤️ Save favorites
    - 📊 View history
    """)
    st.stop()

# =========================================================
# MAIN APP
# =========================================================
st.title("🍽️ Cravio AI")
st.caption("Smart food recommendations with login, history, AI personalization, and live restaurant search.")

budget = st.slider("Budget (₹)", 20, 500, 150)

total_items = len(df)
veg_items = len(df[df["veg_type"] == "Veg"])
avg_price = int(((df["min_price"] + df["max_price"]) / 2).mean())

m1, m2 = st.columns(2)
m1.metric("Total Items", total_items)
m2.metric("Your Budget", f"₹{budget}")

m3, m4 = st.columns(2)
m3.metric("Veg Items", veg_items)
m4.metric("Avg Price", f"₹{avg_price}")

st.markdown("### Tell us what you want")

meal_time = st.selectbox("Meal time", ["Breakfast", "Lunch", "Snacks", "Dinner"])
veg_type = st.radio("Food preference", ["Veg", "Non-Veg", "Both"], horizontal=True)
food_zone = st.selectbox("Food zone", ["Any", "Local Street Food", "Cafe Style", "Healthy Picks", "Quick Bites"])
area = st.selectbox("📍 Area (Pune)", ["FC Road", "Baner", "Kothrud", "Viman Nagar", "Hinjewadi", "Wakad", "Camp"])

c1, c2 = st.columns(2)
with c1:
    mood = st.selectbox("Mood", ["Light", "Comfort", "Heavy", "Spicy"])
with c2:
    spice_level = st.selectbox("Spice level", ["Mild", "Medium", "Spicy"])

health_type = st.selectbox("Food type", ["Healthy", "Filling", "Junk"])

b1, b2, b3 = st.columns(3)
with b1:
    find_food = st.button("🍴 Find My Food", use_container_width=True)
with b2:
    surprise_food = st.button("🍀 Surprise Me", use_container_width=True)
with b3:
    ai_food = st.button("🤖 AI Recommend", use_container_width=True)

# =========================================================
# ACTIONS
# =========================================================
if find_food:
    ranked_df = score_foods(
        df, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget,
        user_id=st.session_state.user_id
    )
    st.session_state.last_results = ranked_df
    st.session_state.last_action = "find"

if surprise_food:
    temp_df = apply_filters(df, veg_type, food_zone)
    in_budget = temp_df[(temp_df["min_price"] <= budget) & (temp_df["max_price"] >= budget)]
    if not in_budget.empty:
        temp_df = in_budget
    st.session_state.last_results = temp_df.sample(min(1, len(temp_df))) if not temp_df.empty else pd.DataFrame()
    st.session_state.last_action = "surprise"

if ai_food:
    ranked_df = score_foods(
        df, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget,
        user_id=st.session_state.user_id
    )
    st.session_state.last_results = ranked_df
    st.session_state.last_action = "ai"

# =========================================================
# SHOW RESULTS
# =========================================================
if st.session_state.last_action in ["find", "ai"] and st.session_state.last_results is not None:
    result_df = st.session_state.last_results.head(5)
    st.markdown("---")

    if st.session_state.last_action == "ai":
        st.subheader("🤖 AI-Powered Picks for You")
    else:
        st.subheader("🍽️ Top Picks for You")

    if not result_df.empty:
        best_score = int(result_df["score"].max())
        in_budget_count = len(result_df[(result_df["min_price"] <= budget) & (result_df["max_price"] >= budget)])

        s1, s2, s3 = st.columns(3)
        s1.metric("Top Picks", len(result_df))
        s2.metric("Best Score", best_score)
        s3.metric("Budget Matches", in_budget_count)

        for _, row in result_df.iterrows():
            save_history(st.session_state.user_id, row, action_type="viewed")
            render_food_card(row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget, area, show_score=True)
    else:
        st.warning("No food matched your filters.")

elif st.session_state.last_action == "surprise" and st.session_state.last_results is not None:
    st.markdown("---")
    st.subheader("🎉 Surprise Pick")

    if not st.session_state.last_results.empty:
        row = st.session_state.last_results.iloc[0]
        save_history(st.session_state.user_id, row, action_type="viewed")
        render_food_card(row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget, area, show_score=False)
    else:
        st.warning("No surprise item available.")

# =========================================================
# USER HISTORY
# =========================================================
st.markdown("---")
st.subheader("📜 Your Food History")

history = get_user_history(st.session_state.user_id, limit=15)
if history:
    history_df = pd.DataFrame([dict(x) for x in history])
    show_cols = ["food_name", "meal_time", "cuisine", "veg_type", "food_zone", "action_type", "created_at"]
    st.dataframe(history_df[show_cols], use_container_width=True)
else:
    st.info("No history yet. Start exploring food suggestions.")

# =========================================================
# DATA PREVIEW
# =========================================================
with st.expander("See full food dataset"):
    st.dataframe(df, use_container_width=True)

st.markdown("---")
st.markdown(
    """
    <div style='text-align:center; padding:15px 0;'>
        <div style='color:#9ca3af; font-size:14px;'>
            Smart food recommendations powered by AI
        </div>
        <div style='margin-top:8px; font-size:18px; font-weight:600; color:#fbbf24;'>
             Built by Muffin 🧁
        </div>
    </div>
    """,
    unsafe_allow_html=True
)