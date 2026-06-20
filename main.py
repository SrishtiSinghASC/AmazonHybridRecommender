from fastapi import FastAPI
from backend.recommender import hybrid_user, hybrid_product
from backend.sentiment import predict_sentiment

app = FastAPI(title="Amazon Hybrid Recommender API")


@app.get("/")
def home():
    return {"status": "running"}


@app.post("/recommend/user")
def recommend_user(req: dict):
    return hybrid_user(
        user_id=req["user_id"],
        query=req.get("query", ""),
        top_n=req.get("top_n", 5)
    )


@app.post("/recommend/product")
def recommend_product(req: dict):
    return hybrid_product(
        product_id=req["product_id"],
        query=req.get("query", ""),
        top_n=req.get("top_n", 5)
    )


@app.post("/sentiment")
def sentiment(req: dict):
    return predict_sentiment(req["text"])
