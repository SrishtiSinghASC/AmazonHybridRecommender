import streamlit as st
import requests
import pandas as pd
from urllib.parse import quote_plus

# =========================
# CONFIG
# =========================
BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="AI Shopping Assistant", layout="wide")

# =========================
# LOAD DATA
# =========================
product_df = pd.read_csv("artifacts/product_df.csv")
product_df["product_id"] = product_df["product_id"].astype(str)
product_lookup = product_df.set_index("product_id").to_dict("index")

# =========================
# STYLE (HTML+CSS FIXED)
# =========================
st.markdown("""
<style>
.card {
    background: white;
    padding: 15px;
    border-radius: 12px;
    box-shadow: 0px 6px 20px rgba(0,0,0,0.08);
    text-align: center;
}
.product-title {
    font-size: 16px;
    font-weight: bold;
}
.price {
    color: #6a0dad;
    font-weight: bold;
}
.rating {
    color: #f4b400;
}
</style>
""", unsafe_allow_html=True)

# =========================
# SESSION
# =========================
if "messages" not in st.session_state:
    st.session_state.messages = []

if "cart" not in st.session_state:
    st.session_state.cart = []

# =========================
# BACKEND CALL
# =========================
def fetch_recommendations(user_id, query, top_n):
    try:
        res = requests.post(
            f"{BACKEND_URL}/recommend/user",
            json={"user_id": user_id, "query": query, "top_n": top_n}
        )
        return res.json().get("results", [])
    except Exception as e:
        st.error(e)
        return []

# =========================
# PRODUCT MAPPING
# =========================
def map_product(item, query):
    pid = str(item.get("product_id"))
    data = product_lookup.get(pid, {})

    return {
        "name": f"{query.title()} Product ({pid})",
        "rating": round(float(data.get("avg_rating", item.get("score", 0)*5)), 2),
        "reviews": int(data.get("review_count", 50)),
        "price": f"₹{int(200 + item.get('score', 0)*1000)}",
        "image": f"https://via.placeholder.com/300x300.png?text={pid}",
        "link" : f"https://www.amazon.in/dp/{pid}",
        "fallback_link" : f"https://www.amazon.in/s?k={query.replace(' ', '+')}",
        "asin": pid
    }

# =========================
# RENDER CARD
# =========================
def render_card(product, key):

    st.markdown('<div class="card">', unsafe_allow_html=True)

    st.image(product["image"], use_container_width=True)

    st.markdown(
        f'<div class="product-title">{product["name"]}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="price">{product["price"]}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="rating">⭐ {product["rating"]} | {product["reviews"]} reviews</div>',
        unsafe_allow_html=True
    )

    st.markdown('</div>', unsafe_allow_html=True)

    st.link_button("🔗 Try Product Page", product["link"])
    st.link_button("🔍 Search Similar", product["fallback_link"])

    if st.button("🛒 Add to Cart", key=key):
        st.session_state.cart.append(product)
        st.success("Added to cart!")

# =========================
# SIDEBAR
# =========================
with st.sidebar:
    st.header("Settings")

    user_id = st.text_input("User ID", "demo_user")
    top_n = st.slider("Top Products", 3, 8, 5)

    st.subheader("Cart")
    if not st.session_state.cart:
        st.write("Empty")
    else:
        for item in st.session_state.cart:
            st.write(item["name"])

# =========================
# HEADER
# =========================
st.title("🛍️ AI Shopping Assistant")
st.markdown("### Hybrid Recommendation System")

# =========================
# CHAT HISTORY
# =========================
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# =========================
# INPUT
# =========================
prompt = st.chat_input("Search products...")

if prompt:

    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    recs = fetch_recommendations(user_id, prompt, top_n)

    st.session_state.messages.append({
        "role": "assistant",
        "content": f"Results for {prompt}"
    })

    with st.chat_message("assistant"):

        if not recs:
            st.warning("No results found")
        else:
            cols = st.columns(len(recs))

            for i, item in enumerate(recs):
                product = map_product(item, prompt)

                with cols[i]:   # ✅ FIXED BUG HERE
                    render_card(product, f"k{i}")

# =========================
# SUGGESTIONS
# =========================
if len(st.session_state.messages) == 0:
    st.subheader("Try queries")
    st.markdown("""
- best shampoo  
- skincare products  
- trending beauty  
""")
