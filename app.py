import logging
import re
from pathlib import Path

import emoji
import pandas as pd
import torch
import streamlit as st
from transformers import BertForSequenceClassification, PreTrainedTokenizerFast


BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "model" / "model_uatas"

@st.cache_resource
def load_resources():
    tokenizer = PreTrainedTokenizerFast.from_pretrained(str(MODEL_DIR), local_files_only=True)
    model = BertForSequenceClassification.from_pretrained(
        str(MODEL_DIR),
        local_files_only=True,
    )
    model.eval()

    kamus_path = MODEL_DIR / "kamus_alay.csv"
    kamus = pd.read_csv(kamus_path)
    normalisasi = {}
    for _, row in kamus.dropna().iterrows():
        alay = str(row["alay"]).strip().lower()
        baku = str(row["baku"]).strip().lower()
        if alay:
            normalisasi[alay] = baku
    return tokenizer, model, normalisasi


def repeatchar_clean(text):
    characters = (
        "abcdefghijklmnopqrstuvwxyz"
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    )
    for character in characters:
        charac_long = 5
        while charac_long > 2:
            text = text.replace(character * charac_long, character)
            charac_long -= 1
    return text


def clean_review(text):
    text = text.lower()
    text = re.sub(r"\n", " ", text)
    text = emoji.demojize(text)
    text = re.sub(r":[A-Za-z_-]+:", " ", text)
    text = re.sub(r"([xX;:]'?[dDpPvVoO3)(])", " ", text)
    text = re.sub(r"https?://\S+|www\.\S+", "", text)
    text = re.sub(r"@[^\s]+[\s]? ", " ", text)
    text = re.sub(r"@[^\s]+", " ", text)
    text = re.sub(r"#(\S+)", r"\1", text)
    text = re.sub(r"[^a-zA-Z,.?!]+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)
    text = repeatchar_clean(text)
    text = re.sub(r"[ ]+", " ", text)
    return text.strip()


def normalize_review(text, normalisasi):
    tokens = re.findall(r"\S+", text)
    normalized = [
        normalisasi.get(token.lower(), token)
        for token in tokens
    ]
    return " ".join(normalized).strip()


def predict(review):
    if not review.strip() or len(review) > 5000:
        return {"error": "Masukkan teks antara 1 dan 5.000 karakter."}
    cleaned = clean_review(review.strip())
    if not cleaned:
        return {"error": "Ulasan tidak mengandung teks yang dapat dianalisis."}
    tokenizer, model, normalisasi = load_resources()
    normalized = normalize_review(cleaned, normalisasi)
    truncated = len(tokenizer(normalized)["input_ids"]) > 512
    inputs = tokenizer(normalized, return_tensors="pt", truncation=True, max_length=512)
    with torch.inference_mode():
        probabilities = torch.softmax(model(**inputs).logits[0], dim=-1)
    scores = {model.config.id2label[i]: 100 * float(p) for i, p in enumerate(probabilities)}
    sentiment = max(scores, key=scores.get)
    return {
        "sentiment": sentiment,
        "confidence": scores[sentiment],
        "probabilities": scores,
        "preprocessing": {"lowercase_clean": cleaned, "normalized": normalized},
        "truncated": truncated,
    }


def handle_submission():
    request = st.session_state.dashboard.submission
    try:
        result = predict(request["text"])
    except Exception:
        logging.exception("Prediksi sentimen gagal")
        result = {"error": "Model belum dapat memproses ulasan. Silakan coba lagi."}
    st.session_state.result = {"id": request["id"], **result}


st.set_page_config(page_title="Analisis Sentimen", layout="wide")
st.html("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');
[data-testid="stMainBlockContainer"] {max-width: none; padding: 0;}
[data-testid="stHeader"] {background: transparent; pointer-events: none;}
[data-testid="stToolbar"] {pointer-events: auto;}
</style>
""")
dashboard = st.components.v2.component(
    "sentiment_dashboard",
    html=(BASE_DIR / "templates/index.html").read_text(),
    css=(BASE_DIR / "static/style.css").read_text(),
    js=(BASE_DIR / "static/script.js").read_text(),
)
dashboard(key="dashboard", data=st.session_state.get("result"), on_submission_change=handle_submission)
