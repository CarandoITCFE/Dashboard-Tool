"""
similarity.py
-------------
Controllo sovrapposizioni: rileva articoli uguali o semanticamente simili
proposti nei mesi precedenti (es. "borraccia gatto" vs "borraccia sport",
ma anche sinonimi come "thermos" vs "borraccia").

Usa embeddings multilingua locali (sentence-transformers). Il modello viene
scaricato automaticamente al primo avvio (~120 MB) e poi funziona offline.

Dipendenze: sentence-transformers, numpy
"""

from __future__ import annotations

import numpy as np
import pandas as pd

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"

_model = None  # caricato pigramente


# ---------------------------------------------------------------------------
# Testo rappresentativo dell'articolo
# ---------------------------------------------------------------------------
def build_item_text(row: pd.Series) -> str:
    """Costruisce la descrizione dell'articolo da confrontare."""
    for col in ("Descrizione Prestazione", "Descrizione Prestazione ENG", "Nome Iniziativa"):
        val = row.get(col)
        if isinstance(val, str) and val.strip() and val.strip() != "Non specificato":
            return val.strip()
    return ""


# ---------------------------------------------------------------------------
# Embeddings
# ---------------------------------------------------------------------------
def get_model():
    """Carica il modello una sola volta."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # import pigro

        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: list[str]) -> np.ndarray:
    """Restituisce embeddings L2-normalizzati (coseno = prodotto scalare)."""
    model = get_model()
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


# ---------------------------------------------------------------------------
# Rilevamento conflitti
# ---------------------------------------------------------------------------
def find_conflicts(
    df: pd.DataFrame,
    embeddings: np.ndarray,
    window_months: int = 2,
    threshold: float = 0.75,
    include_same_month: bool = True,
) -> pd.DataFrame:
    """
    Per ogni prestazione, cerca articoli simili nei `window_months` mesi
    di calendario precedenti (campo Mese) e — se `include_same_month` —
    anche all'interno dello stesso mese (duplicati contemporanei).

    Parametri
    ---------
    df : DataFrame con colonne `_mese_abs` (indice assoluto del mese),
         `Mese`, e il testo articolo in `_item_text`.
    embeddings : matrice (n_righe, dim) allineata alle righe di df.
    window_months : ampiezza della finestra di controllo.
    threshold : similarità coseno minima (0-1) per segnalare un conflitto.
    include_same_month : se True, segnala anche articoli simili nello stesso mese.

    Ritorna
    -------
    DataFrame con un conflitto per riga, ordinato per similarità decrescente.
    """
    valid = df["_item_text"].str.len() > 0
    idx = np.flatnonzero(valid.to_numpy())
    if len(idx) < 2:
        return pd.DataFrame()

    sub = df.iloc[idx].reset_index(drop=True)
    emb = embeddings[idx]
    sim = emb @ emb.T  # coseno (embeddings normalizzati)

    mesi = sub["_mese_abs"].to_numpy()
    rows = []
    for i in range(len(sub)):
        if not np.isfinite(mesi[i]):
            continue
        for j in range(len(sub)):
            if i == j or not np.isfinite(mesi[j]):
                continue
            diff = mesi[i] - mesi[j]
            same_month = diff == 0
            if same_month:
                # coppia contata una sola volta (j < i) e solo se richiesto
                if not include_same_month or j > i:
                    continue
            elif not (1 <= diff <= window_months):
                continue  # mese precedente ma fuori finestra, o mese successivo
            if sim[i, j] >= threshold:
                rows.append(
                    {
                        "Tipo": "Stesso mese" if same_month else "Mese precedente",
                        "Articolo": sub.at[i, "_item_text"],
                        "Mese": sub.at[i, "Mese"],
                        "Articolo precedente": sub.at[j, "_item_text"],
                        "Mese precedente": sub.at[j, "Mese"],
                        "Mesi di distanza": int(diff),
                        "Similarità": round(float(sim[i, j]) * 100, 1),
                        "Categoria": sub.at[i, "Categoria"] if "Categoria" in sub.columns else "",
                        "Categoria precedente": sub.at[j, "Categoria"] if "Categoria" in sub.columns else "",
                        "Offer Leader": sub.at[i, "Offer Leader"] if "Offer Leader" in sub.columns else "",
                        "_record_id": sub.at[i, "_record_id"],
                    }
                )

    if not rows:
        return pd.DataFrame()
    return (
        pd.DataFrame(rows)
        .sort_values("Similarità", ascending=False)
        .reset_index(drop=True)
    )