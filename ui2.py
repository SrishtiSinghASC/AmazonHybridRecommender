import streamlit as st
import random
import requests
import re
from bs4 import BeautifulSoup

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="AI Shopping Assistant",
    layout="wide",
    page_icon="🛍️"
)

# =========================
# CUSTOM CSS
# =========================
st.markdown("""
<style>
.main-title {
    font-size: 42px;
    font-weight: 800;
    color: #1f2937;
}
.sub-caption {
    color: #6b7280;
    font-size: 16px;
}
.product-card {
    border: 1px solid #e5e7eb;
    border-radius: 16px;
    padding: 14px;
    background-color: #ffffff;
    box-shadow: 0 4px 10px rgba(0,0,0,0.05);
    min-height: 430px;
}
.product-name {
    font-size: 17px;
    font-weight: 700;
    color: #111827;
    min-height: 48px;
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

st.markdown('<div class="main-title">🛍️ AI Shopping Assistant</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-caption">Demo Version: Recommendations + Product Images + Links + ASIN Product Pull</div>',
    unsafe_allow_html=True
)

# =========================
# SESSION STATE
# =========================
if "messages" not in st.session_state:
    st.session_state.messages = []

if "cart" not in st.session_state:
    st.session_state.cart = []

if "asin_products" not in st.session_state:
    st.session_state.asin_products = []

# =========================
# DUMMY PRODUCT DATA WITH IMAGE + LINK
# =========================
products = [
    {
        "name": "Herbal Shampoo",
        "rating": 4.5,
        "reviews": 120,
        "price": "₹299",
        "category": "Hair Care",
        "image": "https://images.unsplash.com/photo-1620916566398-39f1143ab7be?w=500",
        "link": "https://www.amazon.in/s?k=herbal+shampoo",
        "asin": "DEMO001"
    },
    {
        "name": "Moisturizing Lotion",
        "rating": 4.7,
        "reviews": 85,
        "price": "₹450",
        "category": "Skin Care",
        "image": "https://images.unsplash.com/photo-1556228578-8c89e6adf883?w=500",
        "link": "https://www.amazon.in/s?k=moisturizing+lotion",
        "asin": "DEMO002"
    },
    {
        "name": "Hair Serum",
        "rating": 4.3,
        "reviews": 60,
        "price": "₹350",
        "category": "Hair Care",
        "image": "https://images.unsplash.com/photo-1608248597279-f99d160bfcbc?w=500",
        "link": "https://www.amazon.in/s?k=hair+serum",
        "asin": "DEMO003"
    },
    {
        "name": "Face Cleanser",
        "rating": 4.6,
        "reviews": 145,
        "price": "₹250",
        "category": "Skin Care",
        "image": "https://images.unsplash.com/photo-1556228720-195a672e8a03?w=500",
        "link": "https://www.amazon.in/s?k=face+cleanser",
        "asin": "DEMO004"
    },
    {
        "name": "Body Wash",
        "rating": 4.4,
        "reviews": 90,
        "price": "₹399",
        "category": "Body Care",
        "image": "https://images.unsplash.com/photo-1619451427882-6aaaded0cc61?w=500",
        "link": "https://www.amazon.in/s?k=body+wash",
        "asin": "DEMO005"
    },
    {
        "name": "Conditioner",
        "rating": 4.2,
        "reviews": 70,
        "price": "₹320",
        "category": "Hair Care",
        "image": "https://images.unsplash.com/photo-1620916566398-39f1143ab7be?w=500",
        "link": "https://www.amazon.in/s?k=conditioner",
        "asin": "DEMO006"
    },
    {
        "name": "Face Cream",
        "rating": 4.8,
        "reviews": 200,
        "price": "₹550",
        "category": "Skin Care",
        "image": "https://images.unsplash.com/photo-1571781926291-c477ebfd024b?w=500",
        "link": "https://www.amazon.in/s?k=face+cream",
        "asin": "DEMO007"
    },
]

# =========================
# HELPER FUNCTIONS
# =========================
def get_price_number(price):
    """
    Converts price like ₹299, $16.99, 299 to numeric value.
    """
    if price is None:
        return 999999

    price_str = str(price)
    nums = re.findall(r"\d+\.?\d*", price_str)

    if not nums:
        return 999999

    return float(nums[0])


def safe_get(data, keys, default=None):
    """
    Tries multiple possible keys from ScraperAPI JSON response.
    """
    for key in keys:
        if isinstance(data, dict) and key in data and data[key]:
            return data[key]
    return default


def normalize_scraperapi_product(data, asin, tld="in"):
    """
    Converts ScraperAPI product JSON into app product format.
    """
    name = safe_get(data, ["name", "title", "product_title"], f"Amazon Product {asin}")

    price = safe_get(
        data,
        ["pricing", "price", "price_string", "final_price", "current_price"],
        "Price not available"
    )

    rating_raw = safe_get(
        data,
        ["average_rating", "rating", "stars"],
        0
    )

    reviews_raw = safe_get(
        data,
        ["total_reviews", "reviews_count", "ratings_total"],
        0
    )

    image = safe_get(
        data,
        ["image", "main_image", "product_image"],
        "https://via.placeholder.com/400x400.png?text=No+Image"
    )

    product_url = safe_get(
        data,
        ["url", "product_url"],
        f"https://www.amazon.{tld}/dp/{asin}"
    )

    try:
        rating = float(str(rating_raw).split()[0])
    except:
        rating = 0.0

    try:
        reviews = int(str(reviews_raw).replace(",", "").split()[0])
    except:
        reviews = 0

    return {
        "name": name,
        "rating": rating,
        "reviews": reviews,
        "price": str(price),
        "category": "Amazon ASIN Product",
        "image": image,
        "link": product_url,
        "asin": asin
    }


def fetch_product_by_asin_scraperapi(api_key, asin, country_code="in", tld="in"):
    """
    Pull product details using ScraperAPI Amazon structured product endpoint.
    """
    endpoint = "https://api.scraperapi.com/structured/amazon/product"

    params = {
        "api_key": api_key,
        "asin": asin,
        "country_code": country_code,
        "tld": tld
    }

    try:
        response = requests.get(endpoint, params=params, timeout=30)

        if response.status_code == 200:
            data = response.json()
            return normalize_scraperapi_product(data, asin, tld)

        return {
            "error": f"ScraperAPI structured endpoint failed with status code {response.status_code}"
        }

    except Exception as e:
        return {"error": str(e)}


def fetch_product_by_asin_html(api_key, asin, tld="in"):
    """
    Fallback: Pull Amazon page through ScraperAPI raw HTML and parse using BeautifulSoup.
    """
    amazon_url = f"https://www.amazon.{tld}/dp/{asin}"

    endpoint = "https://api.scraperapi.com"

    params = {
        "api_key": api_key,
        "url": amazon_url,
        "render": "true"
    }

    try:
        response = requests.get(endpoint, params=params, timeout=30)

        if response.status_code != 200:
            return {
                "error": f"HTML fallback failed with status code {response.status_code}"
            }

        soup = BeautifulSoup(response.text, "lxml")

        title_el = soup.select_one("#productTitle")
        price_el = soup.select_one(".a-price .a-offscreen")
        rating_el = soup.select_one("#acrPopover")
        review_el = soup.select_one("#acrCustomerReviewText")
        image_el = soup.select_one("#landingImage")

        title = title_el.get_text(strip=True) if title_el else f"Amazon Product {asin}"
        price = price_el.get_text(strip=True) if price_el else "Price not available"

        rating = 0.0
        if rating_el and rating_el.get("title"):
            try:
                rating = float(rating_el.get("title").split()[0])
            except:
                rating = 0.0

        reviews = 0
        if review_el:
            try:
                reviews = int(re.sub(r"[^\d]", "", review_el.get_text(strip=True)))
            except:
                reviews = 0

        image = image_el.get("src") if image_el else "https://via.placeholder.com/400x400.png?text=No+Image"

        return {
            "name": title,
            "rating": rating,
            "reviews": reviews,
            "price": price,
            "category": "Amazon ASIN Product",
            "image": image,
            "link": amazon_url,
            "asin": asin
        }

    except Exception as e:
        return {"error": str(e)}


def demo_product_from_asin(asin, tld="in"):
    """
    Demo fallback if no ScraperAPI key is supplied.
    """
    return {
        "name": f"Demo Amazon Product for ASIN {asin}",
        "rating": round(random.uniform(4.0, 4.9), 1),
        "reviews": random.randint(50, 500),
        "price": f"₹{random.randint(299, 1499)}",
        "category": "Demo ASIN Product",
        "image": "https://via.placeholder.com/400x400.png?text=Amazon+Product",
        "link": f"https://www.amazon.{tld}/dp/{asin}",
        "asin": asin
    }


def score_product(p):
    """
    Hybrid scoring logic:
    rating + popularity + budget friendliness.
    """
    price_num = get_price_number(p.get("price", "999999"))
    rating_score = float(p.get("rating", 0))
    review_score = min(float(p.get("reviews", 0)) / 100, 5)
    price_score = 5 / max(price_num / 100, 1)

    final_score = (
        0.50 * rating_score +
        0.30 * review_score +
        0.20 * price_score
    )

    return final_score


def get_recommendations(query, product_pool, mode, min_rating, max_budget):
    """
    Recommendation logic based on query + filters + mode.
    """
    query = query.lower().strip()

    filtered = [
        p for p in product_pool
        if float(p.get("rating", 0)) >= min_rating
        and get_price_number(p.get("price", "999999")) <= max_budget
    ]

    if not filtered:
        filtered = product_pool

    if "budget" in query or "cheap" in query or "low price" in query:
        return sorted(filtered, key=lambda x: get_price_number(x["price"]))[:5]

    if "rating" in query or "best" in query or "top" in query:
        return sorted(filtered, key=lambda x: x["rating"], reverse=True)[:5]

    if "trending" in query or "popular" in query or "reviews" in query:
        return sorted(filtered, key=lambda x: x["reviews"], reverse=True)[:5]

    if "shampoo" in query:
        result = [p for p in filtered if "shampoo" in p["name"].lower()]
        return result[:5] if result else filtered[:5]

    if "cream" in query:
        result = [p for p in filtered if "cream" in p["name"].lower()]
        return result[:5] if result else filtered[:5]

    if "cleanser" in query:
        result = [p for p in filtered if "cleanser" in p["name"].lower()]
        return result[:5] if result else filtered[:5]

    if mode == "Best Quality":
        return sorted(filtered, key=lambda x: x["rating"], reverse=True)[:5]

    elif mode == "Budget Friendly":
        return sorted(filtered, key=lambda x: get_price_number(x["price"]))[:5]

    elif mode == "Trending":
        return sorted(filtered, key=lambda x: x["reviews"], reverse=True)[:5]

    elif mode == "Hybrid AI Score":
        return sorted(filtered, key=score_product, reverse=True)[:5]

    return random.sample(filtered, min(5, len(filtered)))


def render_product_card(product, key_prefix="product"):
    """
    Displays image, product info, link button, and add-to-cart button.
    """
    st.markdown('<div class="product-card">', unsafe_allow_html=True)

    st.image(product["image"], use_container_width=True)

    st.markdown(
        f'<div class="product-name">{product["name"]}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="price-text">{product["price"]}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="small-text">⭐ Rating: {product["rating"]}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="small-text">📊 Reviews: {product["reviews"]}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<span class="badge">{product["category"]}</span>',
        unsafe_allow_html=True
    )

    st.write("")

    if product.get("link"):
        st.link_button("🔗 View Product", product["link"], use_container_width=True)

    if st.button("🛒 Add to Cart", key=f"{key_prefix}_{product['asin']}_{product['name']}"):
        st.session_state.cart.append(product)
        st.success(f"Added {product['name']} to cart!")

    st.markdown("</div>", unsafe_allow_html=True)


# =========================
# SIDEBAR
# =========================
with st.sidebar:
    st.header("⚙️ Settings")

    user_id = st.text_input("User ID", "User_123")

    st.subheader("🎯 Recommendation Controls")

    mode = st.selectbox(
        "Recommendation Mode",
        ["Best Quality", "Budget Friendly", "Trending", "Hybrid AI Score"]
    )

    min_rating = st.slider("Minimum Rating", 0.0, 5.0, 4.0, 0.1)
    max_budget = st.slider("Max Budget", 100, 3000, 1000, 50)

    st.divider()

    st.subheader("🔎 Pull Product by ASIN")

    scraper_api_key = st.text_input(
        "ScraperAPI Key",
        type="password",
        help="Paste your ScraperAPI key here. If blank, demo ASIN product will be generated."
    )

    asin_input = st.text_input("Enter Amazon ASIN", "")

    country_code = st.selectbox(
        "Country Code",
        ["in", "us", "uk", "ca", "de"],
        index=0
    )

    tld_map = {
        "in": "in",
        "us": "com",
        "uk": "co.uk",
        "ca": "ca",
        "de": "de"
    }

    tld = tld_map.get(country_code, "in")

    fetch_btn = st.button("Fetch Product by ASIN")

    if fetch_btn and asin_input.strip():
        asin_clean = asin_input.strip()

        with st.spinner("Fetching product details..."):
            if scraper_api_key.strip():
                product_data = fetch_product_by_asin_scraperapi(
                    api_key=scraper_api_key.strip(),
                    asin=asin_clean,
                    country_code=country_code,
                    tld=tld
                )

                if product_data.get("error"):
                    st.warning(product_data["error"])
                    st.info("Trying HTML fallback...")

                    product_data = fetch_product_by_asin_html(
                        api_key=scraper_api_key.strip(),
                        asin=asin_clean,
                        tld=tld
                    )

                if product_data.get("error"):
                    st.error(product_data["error"])
                    st.info("Using demo fallback product instead.")
                    product_data = demo_product_from_asin(asin_clean, tld)

            else:
                st.info("No ScraperAPI key provided. Using demo ASIN product.")
                product_data = demo_product_from_asin(asin_clean, tld)

            st.session_state.asin_products.append(product_data)
            st.success("Product added to recommendation pool!")

    st.divider()

    st.subheader("🛒 Cart")

    if not st.session_state.cart:
        st.caption("Cart is empty")
    else:
        total = 0

        for i, item in enumerate(st.session_state.cart):
            st.write(f"{i + 1}. {item['name']} - {item['price']}")
            total += get_price_number(item["price"])

        st.success(f"Estimated Total: ₹{round(total, 2)}")

        if st.button("Clear Cart"):
            st.session_state.cart = []
            st.rerun()

    st.divider()

    st.markdown("💡 Try queries:")
    st.markdown("- best shampoo")
    st.markdown("- budget product")
    st.markdown("- highly rated items")
    st.markdown("- trending skin care")
    st.markdown("- best cream")

# =========================
# PRODUCT POOL
# =========================
all_products = products + st.session_state.asin_products

# =========================
# SHOW ASIN PRODUCTS SECTION
# =========================
if st.session_state.asin_products:
    st.subheader("📦 Products Pulled by ASIN")

    asin_cols = st.columns(min(3, len(st.session_state.asin_products)))

    for idx, product in enumerate(st.session_state.asin_products[-3:]):
        with asin_cols[idx % len(asin_cols)]:
            render_product_card(product, key_prefix="asin_card")

    st.divider()

# =========================
# SHOW CHAT HISTORY
# =========================
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# =========================
# USER INPUT
# =========================
prompt = st.chat_input("Ask me for product recommendations...")

if prompt:
    # Save user message
    st.session_state.messages.append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.markdown(prompt)

    # Get recommendations
    recs = get_recommendations(
        query=prompt,
        product_pool=all_products,
        mode=mode,
        min_rating=min_rating,
        max_budget=max_budget
    )

    # Assistant response
    response = f"""
🤖 Based on your query **"{prompt}"**, I analyzed:

✅ user preference intent  
✅ product quality  
✅ ratings and review popularity  
✅ budget and filter settings  
✅ recommendation mode: **{mode}**

### 🎯 Here are the best recommendations:
"""

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })

    with st.chat_message("assistant"):
        st.markdown(response)

        if not recs:
            st.warning("No products matched your search. Try reducing filters.")
        else:
            cols = st.columns(min(5, len(recs)))

            for i, product in enumerate(recs):
                with cols[i % len(cols)]:
                    render_product_card(product, key_prefix=f"rec_{i}")

# =========================
# DEFAULT PRODUCT BROWSER
# =========================
st.divider()
st.subheader("🛍️ Browse Available Products")

display_products = [
    p for p in all_products
    if p["rating"] >= min_rating
    and get_price_number(p["price"]) <= max_budget
]

if not display_products:
    st.warning("No products available for selected filters.")
else:
    browse_cols = st.columns(4)

    for idx, product in enumerate(display_products):
        with browse_cols[idx % 4]:
            render_product_card(product, key_prefix=f"browse_{idx}")