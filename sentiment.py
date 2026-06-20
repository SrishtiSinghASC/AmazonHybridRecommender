from pathlib import Path
import pickle
import tensorflow as tf
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE_DIR = Path(__file__).resolve().parent.parent
ARTIFACT_DIR = BASE_DIR / "artifacts"

keras_path = ARTIFACT_DIR / "sentiment_model.keras"
h5_path = ARTIFACT_DIR / "sentiment_model.h5"

if keras_path.exists():
    model = tf.keras.models.load_model(keras_path)
elif h5_path.exists():
    model = tf.keras.models.load_model(h5_path)
else:
    raise FileNotFoundError("Neither sentiment_model.keras nor sentiment_model.h5 found in artifacts/")

with open(ARTIFACT_DIR / "tokenizer.pkl", "rb") as f:
    tokenizer = pickle.load(f)

MAX_LEN = 200
LABELS = ["negative", "neutral", "positive"]

def predict_sentiment(text: str):
    seq = tokenizer.texts_to_sequences([text])
    pad = pad_sequences(seq, maxlen=MAX_LEN)
    pred = model.predict(pad, verbose=0)[0]

    return {
        "label": LABELS[int(pred.argmax())],
        "confidence": float(max(pred)),
        "probs": {
            "negative": float(pred[0]),
            "neutral": float(pred[1]),
            "positive": float(pred[2]),
        }
    }
