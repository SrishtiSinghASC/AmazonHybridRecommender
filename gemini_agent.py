import google.generativeai as genai
import requests

genai.configure(api_key="YOUR_API_KEY")

model = genai.GenerativeModel("gemini-1.5-flash")

BACKEND = "http://127.0.0.1:8000"


def process_query(query, user_id=None):
    prompt = f"""
    Classify:
    user_recommendation / product_similarity / sentiment

    Query: {query}
    """

    intent = model.generate_content(prompt).text.strip()

    if "user" in intent:
        res = requests.post(
            f"{BACKEND}/recommend/user",
            json={"user_id": user_id, "query": query, "top_n": 5}
        )

    elif "product" in intent:
        res = requests.post(
            f"{BACKEND}/recommend/product",
            json={"product_id": query, "top_n": 5}
        )

    else:
        res = requests.post(
            f"{BACKEND}/sentiment",
            json={"text": query}
        )

    return res.json()
