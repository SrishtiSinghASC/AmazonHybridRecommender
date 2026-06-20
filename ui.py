import streamlit as st
import random
import re

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="AI Shopping Assistant",
    layout="wide",
    page_icon="🛍️"
)

# =========================
# CONSTANTS
# =========================
PLACEHOLDER_IMAGE = "https://via.placeholder.com/400x400.png?text=Product"

# =========================
# CSS
# =========================
st.markdown("""
<style>
.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #111827;
}
.sub-caption {
    color: #6b7280;
    font-size: 16px;
}
.product-card {
    border: 1px solid #e5e7eb;
    border-radius: 16px;
    padding: 14px;
    background-color: white;
    box-shadow: 0 4px 10px rgba(0,0,0,0.06);
    min-height: 460px;
}
.product-name {
    font-size: 16px;
    font-weight: 700;
    color: #111827;
    min-height: 68px;
}
.price-text {
    font-size: 18px;
    font-weight: 700;
    color: #059669;
}
.small-text {
    color: #4b5563;
    font-size: 14px;
}
.badge {
    background-color: #eef2ff;
    color: #3730a3;
    padding: 4px 8px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">🛍️ AI Shopping Assistant</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-caption">Welcome to your best shopping experience</div>',
    unsafe_allow_html=True
)

# =========================
# SESSION STATE
# =========================
if "messages" not in st.session_state:
    st.session_state.messages = []

if "cart" not in st.session_state:
    st.session_state.cart = []

# =========================
# PRODUCT DATA
# =========================
products = [
    {
        "name": "Herbal Shampoo",
        "rating": 4.5,
        "reviews": 120,
        "price": "₹299",
        "category": "Hair Care",
        "image": "https://via.placeholder.com/400x400?text=Shampoo",
        "asin": "B00YQ6X8EO"
    },
    {
        "name": "Moisturizing Lotion",
        "rating": 4.7,
        "reviews": 85,
        "price": "₹450",
        "category": "Skin Care",
        "image": "https://via.placeholder.com/400x400?text=Lotion",
        "asin": "B07XYZ1234"
    },
    {
        "name": "Hair Serum",
        "rating": 4.3,
        "reviews": 60,
        "price": "₹350",
        "category": "Hair Care",
        "image": "https://via.placeholder.com/400x400?text=Serum",
        "asin": "B08ABC5678"
    },
    {
        "name": "Face Cleanser",
        "rating": 4.6,
        "reviews": 145,
        "price": "₹250",
        "category": "Skin Care",
        "image": "https://via.placeholder.com/400x400?text=Cleanser",
        "asin": "B09DEF9012"
    },
    {
        "name": "Body Wash",
        "rating": 4.4,
        "reviews": 90,
        "price": "₹399",
        "category": "Body Care",
        "image": "https://via.placeholder.com/400x400?text=Body+Wash",
        "asin": "B01BODY123"
    },
    {
        "name": "Conditioner",
        "rating": 4.2,
        "reviews": 70,
        "price": "₹320",
        "category": "Hair Care",
        "image": "https://via.placeholder.com/400x400?text=Conditioner",
        "asin": "B02COND456"
    },
    {
        "name": "Face Cream",
        "rating": 4.8,
        "reviews": 200,
        "price": "₹550",
        "category": "Skin Care",
        "image": "https://via.placeholder.com/400x400?text=Cream",
        "asin": "B03FACE789"
    }
]

# =========================
# FUNCTIONS
# =========================
def get_price_number(price):
    nums = re.findall(r"\d+\.?\d*", str(price))
    return float(nums[0]) if nums else 999999


def build_amazon_link(asin):
    return f"https://www.amazon.in/dp/{asin}"


def score_product(product):
    rating_score = product.get("rating", 0)
    review_score = min(product.get("reviews", 0) / 100, 5)
    price_score = 5 / max(get_price_number(product.get("price")), 1)

    return (0.5 * rating_score + 0.3 * review_score + 0.2 * price_score)


def search_products(query, product_pool, mode, min_rating, max_budget, top_n):
    query = query.lower()
    filtered = []

    for p in product_pool:
        if p["rating"] < min_rating:
            continue
        if get_price_number(p["price"]) > max_budget:
            continue

        if query in p["name"].lower() or query in p["category"].lower():
            filtered.append(p)

    if not filtered:
        filtered = product_pool

    if "budget" in query:
        filtered = sorted(filtered, key=lambda x: get_price_number(x["price"]))
    elif "best" in query:
        filtered = sorted(filtered, key=lambda x: x["rating"], reverse=True)
    elif mode == "Hybrid AI Score":
        filtered = sorted(filtered, key=score_product, reverse=True)

    return filtered[:top_n]


def render_product_card(product, key_prefix):
    image_url = product.get("image")

    if not image_url:
        image_url = PLACEHOLDER_IMAGE

    st.markdown('<div class="product-card">', unsafe_allow_html=True)

    st.image(image_url, use_container_width=True)

    st.markdown(f'<div class="product-name">{product["name"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="price-text">{product["price"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="small-text">⭐ {product["rating"]}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="small-text">📊 {product["reviews"]} reviews</div>', unsafe_allow_html=True)
    st.markdown(f'<span class="badge">{product["category"]}</span>', unsafe_allow_html=True)

    link = build_amazon_link(product["asin"])

    st.link_button("🔗 View Product", link, use_container_width=True)

    if st.button("🛒 Add to Cart", key=f"{key_prefix}_{product['asin']}"):
        st.session_state.cart.append(product)
        st.success("Added to cart!")

    st.markdown("</div>", unsafe_allow_html=True)

# =========================
# SIDEBAR
# =========================
with st.sidebar:
    st.header("⚙️ Settings")

    mode = st.selectbox(
        "Recommendation Mode",
        ["Best Quality", "Budget Friendly", "Trending", "Hybrid AI Score"]
    )

    min_rating = st.slider("Minimum Rating", 0.0, 5.0, 4.0)
    max_budget = st.slider("Max Budget", 100, 2000, 1000)
    top_n = st.slider("Top Products", 3, 6, 5)

    st.divider()

    st.subheader("🛒 Cart")

    if not st.session_state.cart:
        st.write("Cart empty")
    else:
        for item in st.session_state.cart:
            st.write(item["name"], item["price"])

# =========================
# CHAT UI
# =========================
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

query = st.chat_input("Search products...")

if query:
    st.session_state.messages.append({"role": "user", "content": query})

    results = search_products(query, products, mode, min_rating, max_budget, top_n)

    with st.chat_message("assistant"):
        st.markdown(f"### Results for '{query}'")

        cols = st.columns(len(results))
        for i, p in enumerate(results):
            with cols[i]:
                render_product_card(p, f"rec_{i}")

# =========================
# BROWSE SECTION
# =========================
st.subheader("🛍️ Browse Products")

cols = st.columns(4)
for i, p in enumerate(products[:8]):
    with cols[i % 4]:
        render_product_card(p, f"browse_{i}")
