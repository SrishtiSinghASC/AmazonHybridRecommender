from pathlib import Path
import joblib
import pandas as pd
from scipy.sparse import load_npz
from sklearn.metrics.pairwise import cosine_similarity

# ============================================================
# PATHS
# ============================================================
BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACT_DIR = BASE_DIR / "artifacts"

# ============================================================
# HELPERS
# ============================================================
def _minmax(series: pd.Series) -> pd.Series:
    series = series.fillna(0)
    if len(series) == 0:
        return series
    mn, mx = series.min(), series.max()
    if mx == mn:
        return pd.Series([0.0] * len(series), index=series.index)
    return (series - mn) / (mx - mn)


# ============================================================
# LOAD ARTIFACTS
# ============================================================
tfidf = joblib.load(ARTIFACT_DIR / "tfidf_vectorizer.pkl")
content_nn = joblib.load(ARTIFACT_DIR / "content_nn_model.pkl")
product_df = pd.read_csv(ARTIFACT_DIR / "product_df.csv")

cf_model = joblib.load(ARTIFACT_DIR / "cf_model.pkl")
user_item_sparse = load_npz(ARTIFACT_DIR / "user_item_sparse.npz")
user_item_matrix = pd.read_csv(ARTIFACT_DIR / "user_item_matrix.csv", index_col=0)
cf_df = pd.read_csv(ARTIFACT_DIR / "cf_interactions.csv")

# Clean columns
product_df["product_id"] = product_df["product_id"].astype(str)
product_df["all_reviews_text"] = product_df["all_reviews_text"].fillna("")
product_df["avg_rating"] = pd.to_numeric(product_df["avg_rating"], errors="coerce").fillna(0)
product_df["review_count"] = pd.to_numeric(product_df["review_count"], errors="coerce").fillna(0)

cf_df["user_id"] = cf_df["user_id"].astype(str)
cf_df["product_id"] = cf_df["product_id"].astype(str)
cf_df["rating"] = pd.to_numeric(cf_df["rating"], errors="coerce").fillna(0)

user_item_matrix.index = user_item_matrix.index.astype(str)

PRODUCT_TFIDF_MATRIX = tfidf.transform(product_df["all_reviews_text"])
product_index = {pid: idx for idx, pid in enumerate(product_df["product_id"].tolist())}
product_meta = product_df[["product_id", "avg_rating", "review_count"]].copy()

# ============================================================
# QUERY RELEVANCE
# ============================================================
def query_product_scores(query: str):
    query = (query or "").strip()
    if not query:
        return pd.DataFrame(columns=["product_id", "query_score"])

    q_vec = tfidf.transform([query])
    sims = cosine_similarity(q_vec, PRODUCT_TFIDF_MATRIX).flatten()

    out = pd.DataFrame({
        "product_id": product_df["product_id"].values,
        "query_score": sims
    }).sort_values("query_score", ascending=False)

    return out


# ============================================================
# FALLBACK POPULAR PRODUCTS
# ============================================================
def popular_products(top_n=5, query=""):
    pop = product_meta.copy()
    pop["rating_norm"] = _minmax(pop["avg_rating"])
    pop["review_norm"] = _minmax(pop["review_count"])
    pop["popular_score"] = 0.70 * pop["rating_norm"] + 0.30 * pop["review_norm"]

    if query:
        q = query_product_scores(query)
        pop = pop.merge(q, on="product_id", how="left")
        pop["query_score"] = pop["query_score"].fillna(0)
        pop["final_score"] = 0.60 * pop["popular_score"] + 0.40 * pop["query_score"]
    else:
        pop["query_score"] = 0
        pop["final_score"] = pop["popular_score"]

    return pop.sort_values("final_score", ascending=False).head(top_n)


# ============================================================
# CONTENT-BASED
# ============================================================
def content_similar(product_id: str, top_n=10):
    product_id = str(product_id)

    if product_id not in product_index:
        return pd.DataFrame(columns=["product_id", "content_score", "avg_rating", "review_count"])

    idx = product_index[product_id]

    distances, indices = content_nn.kneighbors(
        PRODUCT_TFIDF_MATRIX[idx],
        n_neighbors=min(top_n + 1, len(product_df))
    )

    rows = []
    for dist, i in zip(distances[0], indices[0]):
        pid = str(product_df.iloc[i]["product_id"])
        if pid == product_id:
            continue

        rows.append({
            "product_id": pid,
            "content_score": float(1 - dist),
            "avg_rating": float(product_df.iloc[i]["avg_rating"]),
            "review_count": int(product_df.iloc[i]["review_count"])
        })

    return pd.DataFrame(rows).head(top_n)


# ============================================================
# COLLAB FILTERING
# ============================================================
def cf_similar(product_id: str, top_n=10):
    product_id = str(product_id)

    if product_id not in user_item_matrix.index:
        return pd.DataFrame(columns=["product_id", "cf_score"])

    idx = user_item_matrix.index.get_loc(product_id)

    distances, indices = cf_model.kneighbors(
        user_item_sparse[idx],
        n_neighbors=min(top_n + 1, user_item_sparse.shape[0])
    )

    rows = []
    for dist, i in zip(distances[0], indices[0]):
        pid = str(user_item_matrix.index[i])
        if pid == product_id:
            continue
        rows.append({
            "product_id": pid,
            "cf_score": float(1 - dist)
        })

    out = pd.DataFrame(rows).head(top_n)
    if out.empty:
        return out

    return out.merge(product_meta, on="product_id", how="left")


# ============================================================
# FORMAT
# ============================================================
def _format_results(df, top_n=5, reason="Hybrid recommendation"):
    if df is None or df.empty:
        return {"results": []}

    out = df.head(top_n).copy()

    results = []
    for _, row in out.iterrows():
        results.append({
            "product_id": str(row.get("product_id", "")),
            "score": round(float(row.get("final_score", 0)), 4),
            "content_score": round(float(row.get("content_score", 0)), 4),
            "cf_score": round(float(row.get("cf_score", 0)), 4),
            "query_score": round(float(row.get("query_score", 0)), 4),
            "avg_rating": round(float(row.get("avg_rating", 0)), 2),
            "review_count": int(float(row.get("review_count", 0))),
            "reason": reason
        })

    return {"results": results}


# ============================================================
# USER RECOMMENDATION
# ============================================================
def hybrid_user(user_id: str, query="", top_n=5):
    user_id = str(user_id)
    user_history = cf_df[cf_df["user_id"] == user_id].copy()

    # New user fallback
    if user_history.empty:
        pop = popular_products(top_n=top_n, query=query)
        return _format_results(
            pop.assign(content_score=0, cf_score=0),
            top_n=top_n,
            reason="Fallback for new user: popular + query relevance"
        )

    liked = user_history[user_history["rating"] >= 4]["product_id"].tolist()

    if not liked:
        liked = user_history[user_history["rating"] >= 3]["product_id"].tolist()

    if not liked:
        liked = user_history["product_id"].tolist()

    seen = set(user_history["product_id"].tolist())
    content_scores = {}
    cf_scores = {}

    for pid in liked:
        c_df = content_similar(pid, top_n=20)
        for _, row in c_df.iterrows():
            cand = str(row["product_id"])
            if cand in seen:
                continue
            content_scores[cand] = content_scores.get(cand, 0) + float(row["content_score"])

        cf_part = cf_similar(pid, top_n=20)
        for _, row in cf_part.iterrows():
            cand = str(row["product_id"])
            if cand in seen:
                continue
            cf_scores[cand] = cf_scores.get(cand, 0) + float(row["cf_score"])

    candidate_ids = set(content_scores) | set(cf_scores)

    # Sparse-history fallback
    if not candidate_ids:
        pop = popular_products(top_n=top_n, query=query)
        return _format_results(
            pop.assign(content_score=0, cf_score=0),
            top_n=top_n,
            reason="Fallback: sparse user history"
        )

    merged = pd.DataFrame({"product_id": list(candidate_ids)})
    merged["content_score"] = merged["product_id"].map(content_scores).fillna(0)
    merged["cf_score"] = merged["product_id"].map(cf_scores).fillna(0)
    merged = merged.merge(product_meta, on="product_id", how="left")

    q_df = query_product_scores(query)
    merged = merged.merge(q_df, on="product_id", how="left")
    merged["query_score"] = merged["query_score"].fillna(0)

    merged["rating_norm"] = _minmax(merged["avg_rating"])
    merged["review_norm"] = _minmax(merged["review_count"])

    merged["final_score"] = (
        0.45 * merged["content_score"] +
        0.30 * merged["cf_score"] +
        0.15 * merged["query_score"] +
        0.05 * merged["rating_norm"] +
        0.05 * merged["review_norm"]
    )

    merged = merged.sort_values("final_score", ascending=False)

    if merged.empty or float(merged["final_score"].max()) <= 0:
        pop = popular_products(top_n=top_n, query=query)
        return _format_results(
            pop.assign(content_score=0, cf_score=0),
            top_n=top_n,
            reason="Fallback: zero-scoring hybrid candidates"
        )

    return _format_results(
        merged,
        top_n=top_n,
        reason="Hybrid recommendation (content + collaborative + query relevance)"
    )


# ============================================================
# PRODUCT RECOMMENDATION
# ============================================================
def hybrid_product(product_id: str, query="", top_n=5):
    product_id = str(product_id)

    c_df = content_similar(product_id, top_n=30)
    cf_df_sim = cf_similar(product_id, top_n=30)

    merged = pd.merge(c_df, cf_df_sim, on="product_id", how="outer", suffixes=("_c", "_cf"))

    if merged.empty:
        pop = popular_products(top_n=top_n, query=query)
        return _format_results(
            pop.assign(content_score=0, cf_score=0),
            top_n=top_n,
            reason="Fallback: product not found / sparse similarity"
        )

    merged["avg_rating"] = merged[[c for c in merged.columns if "avg_rating" in c]].mean(axis=1)
    merged["review_count"] = merged[[c for c in merged.columns if "review_count" in c]].mean(axis=1)

    merged["content_score"] = merged.get("content_score", 0).fillna(0)
    merged["cf_score"] = merged.get("cf_score", 0).fillna(0)

    q_df = query_product_scores(query)
    merged = merged.merge(q_df, on="product_id", how="left")
    merged["query_score"] = merged["query_score"].fillna(0)

    merged["rating_norm"] = _minmax(merged["avg_rating"])
    merged["review_norm"] = _minmax(merged["review_count"])

    merged["final_score"] = (
        0.50 * merged["content_score"] +
        0.25 * merged["cf_score"] +
        0.15 * merged["query_score"] +
        0.05 * merged["rating_norm"] +
        0.05 * merged["review_norm"]
    )

    merged = merged.sort_values("final_score", ascending=False)

    return _format_results(
        merged,
        top_n=top_n,
        reason="Hybrid product similarity"
    )