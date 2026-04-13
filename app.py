import streamlit as st
import pandas as pd
import urllib.parse

st.set_page_config(
    page_title="Cravio",
    page_icon="🍽️",
    layout="centered"
)

# ----------------------------
# STYLING
# ----------------------------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(180deg, #0f172a, #111827);
    color: white;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 2rem;
    max-width: 900px;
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

hr {
    border: none;
    border-top: 1px solid #374151;
    margin-top: 1rem;
    margin-bottom: 1rem;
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

# ----------------------------
# DATA
# ----------------------------
@st.cache_data
def load_data():
    return pd.read_csv("foods.csv")

def get_food_emoji(food_name: str) -> str:
    food_name = str(food_name).lower()

    if "pizza" in food_name:
        return "🍕"
    if "burger" in food_name:
        return "🍔"
    if "biryani" in food_name:
        return "🍛"
    if "dosa" in food_name:
        return "🥞"
    if "idli" in food_name:
        return "🍘"
    if "sandwich" in food_name:
        return "🥪"
    if "roll" in food_name:
        return "🌯"
    if "salad" in food_name:
        return "🥗"
    if "momos" in food_name:
        return "🥟"
    if "poha" in food_name or "upma" in food_name:
        return "🥣"
    if "pav" in food_name:
        return "🍞"
    if "chicken" in food_name:
        return "🍗"
    if "fish" in food_name:
        return "🐟"
    if "thali" in food_name:
        return "🍱"
    if "fried rice" in food_name:
        return "🍚"
    return "🍽️"

def get_place_search_query(food_name: str, food_zone: str, area: str) -> str:
    location = "Pune" if area == "Near Me" else f"{area}, Pune"
    name = food_name.lower()

    if "vada pav" in name:
        return f"Vada Pav near {location}"
    elif "misal" in name:
        return f"Misal Pav near {location}"
    elif "dosa" in name or "idli" in name:
        return f"South Indian {food_name} near {location}"
    elif "pizza" in name:
        return f"Pizza near {location}"
    elif "burger" in name:
        return f"Burger near {location}"
    elif "biryani" in name:
        return f"Biryani near {location}"
    elif "thali" in name:
        return f"Thali restaurant near {location}"
    elif "momos" in name:
        return f"Momos near {location}"
    elif "salad" in name or "grilled" in name:
        return f"Healthy food near {location}"
    elif "sandwich" in name:
        return f"Sandwich cafe near {location}"
    elif "roll" in name:
        return f"Rolls near {location}"
    elif "poha" in name or "upma" in name:
        return f"{food_name} breakfast near {location}"
    else:
        if food_zone == "Cafe Style":
            return f"{food_name} cafe near {location}"
        elif food_zone == "Local Street Food":
            return f"{food_name} street food near {location}"
        elif food_zone == "Healthy Picks":
            return f"{food_name} healthy food near {location}"
        elif food_zone == "Quick Bites":
            return f"{food_name} quick bites near {location}"
        return f"{food_name} near {location}"

def get_google_maps_link(query: str) -> str:
    encoded_query = urllib.parse.quote_plus(query)
    return f"https://www.google.com/maps/search/?api=1&query={encoded_query}"

def build_reason(row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget):
    reasons = []

    if row["meal_time"] == meal_time:
        reasons.append("matches your meal time")
    if row["mood"] == mood:
        reasons.append("fits your mood")
    if row["spice_level"] == spice_level:
        reasons.append("has your spice level")
    if row["health_type"] == health_type:
        reasons.append("matches your food type")
    if food_zone != "Any" and row["food_zone"] == food_zone:
        reasons.append("fits your food zone")
    if veg_type != "Both" and row["veg_type"] == veg_type:
        reasons.append("matches your food preference")
    if row["min_price"] <= budget <= row["max_price"]:
        reasons.append("fits your budget")

    return ", ".join(reasons) if reasons else "good overall match"

def score_foods(df, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget):
    df_copy = df.copy()
    df_copy["score"] = 0

    df_copy.loc[df_copy["meal_time"] == meal_time, "score"] += 3
    df_copy.loc[df_copy["mood"] == mood, "score"] += 3
    df_copy.loc[df_copy["spice_level"] == spice_level, "score"] += 2
    df_copy.loc[df_copy["health_type"] == health_type, "score"] += 2

    df_copy.loc[
        (df_copy["min_price"] <= budget) & (df_copy["max_price"] >= budget),
        "score"
    ] += 3

    if veg_type != "Both":
        df_copy.loc[df_copy["veg_type"] == veg_type, "score"] += 3

    if food_zone != "Any":
        df_copy.loc[df_copy["food_zone"] == food_zone, "score"] += 2

    return df_copy.sort_values(by=["score", "min_price"], ascending=[False, True])

def render_food_card(
    row,
    meal_time,
    mood,
    spice_level,
    health_type,
    food_zone,
    veg_type,
    budget,
    area,
    show_score=True,
    show_maps=False
):
    emoji = get_food_emoji(row["food_name"])
    reason_text = build_reason(
        row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget
    )

    with st.container(border=True):
        st.markdown(f"### {emoji} {row['food_name']}")

        col_a, col_b = st.columns(2)
        with col_a:
            st.write(f"🍽️ **Meal:** {row['meal_time']}")
            st.write(f"🥗 **Type:** {row['veg_type']}")
            st.write(f"📍 **Zone:** {row['food_zone']}")
        with col_b:
            st.write(f"🌶️ **Spice:** {row['spice_level']}")
            st.write(f"🍴 **Cuisine:** {row['cuisine']}")
            st.write(f"💰 **Price:** ₹{row['min_price']} - ₹{row['max_price']}")

        if show_score:
            st.write(f"💡 **Match Score:** {row['score']}")

        st.write(f"✅ **Why this:** {reason_text}")

        if show_maps:
            search_query = get_place_search_query(row["food_name"], row["food_zone"], area)
            maps_link = get_google_maps_link(search_query)
            st.write(f"🔎 **Search phrase:** {search_query}")
            st.markdown(f"[📍 Open in Google Maps]({maps_link})")

# ----------------------------
# APP START
# ----------------------------
try:
    df = load_data()
except Exception as e:
    st.error(f"Could not load foods.csv: {e}")
    st.stop()

required_columns = {
    "food_name", "meal_time", "veg_type", "cuisine", "mood",
    "spice_level", "health_type", "min_price", "max_price", "food_zone"
}

missing_cols = required_columns - set(df.columns)
if missing_cols:
    st.error(f"foods.csv is missing columns: {', '.join(sorted(missing_cols))}")
    st.stop()

st.title("🍽️ Cravio")
st.caption("Smart food recommendations based on your mood, budget, meal time, food zone, and area")

# ----------------------------
# HERO METRICS
# ----------------------------
budget = st.slider("Budget (₹)", 20, 500, 150)

total_items = len(df)
veg_items = len(df[df["veg_type"] == "Veg"])
avg_price = int(((df["min_price"] + df["max_price"]) / 2).mean())

row1_col1, row1_col2 = st.columns(2)
row1_col1.metric("Total Items", total_items)
row1_col2.metric("Your Budget", f"₹{budget}")

row2_col1, row2_col2 = st.columns(2)
row2_col1.metric("Veg Items", veg_items)
row2_col2.metric("Avg Price", f"₹{avg_price}")

st.markdown("### Tell us what you want")
st.write("Choose your preferences and Cravio will suggest the best options.")

# ----------------------------
# FILTERS
# ----------------------------
meal_time = st.selectbox(
    "Meal time",
    ["Breakfast", "Lunch", "Snacks", "Dinner"]
)

veg_type = st.radio(
    "Food preference",
    ["Veg", "Non-Veg", "Both"],
    horizontal=True
)

food_zone = st.selectbox(
    "Food Zone",
    ["Any", "Local Street Food", "Cafe Style", "Healthy Picks", "Quick Bites"]
)

area = st.selectbox(
    "📍 Area (Pune)",
    ["Near Me", "FC Road", "Baner", "Kothrud", "Viman Nagar", "Hinjewadi"]
)

col1, col2 = st.columns(2)

with col1:
    mood = st.selectbox(
        "Mood",
        ["Light", "Comfort", "Heavy", "Spicy"]
    )

with col2:
    spice_level = st.selectbox(
        "Spice level",
        ["Mild", "Medium", "Spicy"]
    )

health_type = st.selectbox(
    "Food type",
    ["Healthy", "Filling", "Junk"]
)

btn_col1, btn_col2, btn_col3 = st.columns(3)

with btn_col1:
    find_food = st.button("🍴 Find My Food", use_container_width=True, key="find_food_btn")

with btn_col2:
    surprise_food = st.button("🍀 Surprise Me", use_container_width=True, key="surprise_food_btn")

with btn_col3:
    near_me = st.button("📍 Find Near Me", use_container_width=True, key="near_me_btn")

# ----------------------------
# FIND FOOD
# ----------------------------
if find_food:
    ranked_df = score_foods(
        df, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget
    )

    top_df = ranked_df.head(3)
    strong_matches = top_df[top_df["score"] >= 10]

    st.markdown("---")

    if not top_df.empty:
        st.subheader("Top Picks for You 🍽️")

        best_score = int(top_df["score"].max())
        matching_budget_count = len(
            top_df[(top_df["min_price"] <= budget) & (top_df["max_price"] >= budget)]
        )

        summary_col1, summary_col2, summary_col3 = st.columns(3)
        summary_col1.metric("Top Picks", len(top_df))
        summary_col2.metric("Best Score", best_score)
        summary_col3.metric("Budget Matches", matching_budget_count)

        if len(strong_matches) == 0:
            st.info(
                "Your filters are a bit strict, so Cravio is showing the closest matches instead."
            )

        for _, row in top_df.iterrows():
            render_food_card(
                row, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget, area
            )

        st.markdown("### Quick suggestion")
        if budget < 80:
            st.success("Best for this budget: try Local Street Food or Quick Bites.")
        elif budget < 150:
            st.success("You have a balanced budget for street food, dosas, rolls, and sandwiches.")
        else:
            st.success("You can explore premium cafe items, thalis, and bigger meals.")
    else:
        st.warning("No food available right now.")

# ----------------------------
# SURPRISE ME
# ----------------------------
if surprise_food:
    surprise_df = df.copy()

    if veg_type != "Both":
        surprise_df = surprise_df[surprise_df["veg_type"] == veg_type]

    if food_zone != "Any":
        surprise_df = surprise_df[surprise_df["food_zone"] == food_zone]

    surprise_df = surprise_df[
        (surprise_df["min_price"] <= budget) &
        (surprise_df["max_price"] >= 20)
    ]

    st.markdown("---")
    st.subheader("Your surprise food 🎉")

    if not surprise_df.empty:
        row = surprise_df.sample(1).iloc[0]

        render_food_card(
            row,
            meal_time,
            mood,
            spice_level,
            health_type,
            food_zone,
            veg_type,
            budget,
            area,
            show_score=False,
            show_maps=True
        )
        st.success("A random pick based on your selected preference and budget.")
    else:
        st.warning("No surprise food available for this choice.")

# ----------------------------
# FIND NEAR ME
# ----------------------------
if near_me:
    ranked_df = score_foods(
        df, meal_time, mood, spice_level, health_type, food_zone, veg_type, budget
    )

    top_df = ranked_df.head(3)

    st.markdown("---")
    st.subheader("📍 Where to eat nearby")

    if not top_df.empty:
        for _, row in top_df.iterrows():
            render_food_card(
                row,
                meal_time,
                mood,
                spice_level,
                health_type,
                food_zone,
                veg_type,
                budget,
                area,
                show_score=False,
                show_maps=True
            )
    else:
        st.warning("No nearby suggestions available.")

# ----------------------------
# FOOTER
# ----------------------------
st.markdown("---")
st.caption("Cravio helps you pick food faster using mood, budget, meal time, local food style, and area.")