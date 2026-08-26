"""
connection.py
-------------
Connessione ad Airtable (tabella "Fatti (Draft)") e preparazione del DataFrame.

Richiede un file .env nella root del progetto con:
    AIRTABLE_TOKEN=...
    AIRTABLE_BASE_ID=...
    AIRTABLE_TABLE_ID=...

Dipendenze: requests, pandas, python-dotenv
"""

import os
import re

import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

AIRTABLE_TOKEN = os.getenv("AIRTABLE_TOKEN")
AIRTABLE_BASE_ID = os.getenv("AIRTABLE_BASE_ID")
AIRTABLE_TABLE_ID = os.getenv("AIRTABLE_TABLE_ID")

API_URL = f"https://api.airtable.com/v0/{AIRTABLE_BASE_ID}/{AIRTABLE_TABLE_ID}"

# ---------------------------------------------------------------------------
# Colonne attese (devono corrispondere ai nomi dei campi in Airtable)
# ---------------------------------------------------------------------------
FILTER_COLS = [
    "Mese",
    "Tema",
    "Offer Leader",
    "Settore",
    "Reparto",
    "Categoria",
    "Nazionale vs Global",
    "Tipo Offerta",
    "Branded vs Unbranded",
]

ANALYSIS_COLS = [
    "Branded vs Unbranded",
    "Nazionale vs Global",
    "servizio",
    "Trigger di acquisto",
    "Mod. Espositiva",
    "Condizione Reso Coop.ve",
    "Ruolo del prodotto per l'Insegna",
]

# Altre dimensioni categoriche da pulire (gerarchia: Settore>Reparto>Categoria>Subcategoria)
EXTRA_CATEGORICAL = ["Subcategoria"]

CURRENCY_COLS = ["Fatturato", "Prezzo Vendita"]
PERCENT_COLS = ["Margine Obj"]
NUMERIC_COLS = [
    "SKU/Referenze x Prestazione",
    "Valore del venduto",
    "Margine a valore",
    "Qta venduta totale",
    "Immesso",
    "Qta invenduta",
]

MISSING_LABEL = "Non specificato"


# ---------------------------------------------------------------------------
# Fetch da Airtable (con paginazione)
# ---------------------------------------------------------------------------
def fetch_records() -> list[dict]:
    """Scarica tutti i record della tabella gestendo la paginazione."""
    if not all([AIRTABLE_TOKEN, AIRTABLE_BASE_ID, AIRTABLE_TABLE_ID]):
        raise EnvironmentError(
            "Variabili d'ambiente mancanti: controlla AIRTABLE_TOKEN, "
            "AIRTABLE_BASE_ID e AIRTABLE_TABLE_ID nel file .env"
        )

    headers = {"Authorization": f"Bearer {AIRTABLE_TOKEN}"}
    records: list[dict] = []
    params: dict = {"pageSize": 100}

    while True:
        resp = requests.get(API_URL, headers=headers, params=params, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        records.extend(payload.get("records", []))
        offset = payload.get("offset")
        if not offset:
            break
        params["offset"] = offset

    return records


# ---------------------------------------------------------------------------
# Pulizia dati
# ---------------------------------------------------------------------------
def _parse_currency(value) -> float | None:
    """'€29.90' -> 29.90 ; gestisce anche numeri già puliti."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    cleaned = re.sub(r"[^\d.,-]", "", str(value)).replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _parse_percent(value) -> float | None:
    """'15.00%' -> 15.0 ; 0.15 (numero Airtable) -> 15.0."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)):
        return float(value) * 100 if abs(float(value)) <= 1 else float(value)
    cleaned = re.sub(r"[^\d.,-]", "", str(value)).replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _flatten(value):
    """Airtable può restituire liste (multi-select / linked records)."""
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    return value


def records_to_dataframe(records: list[dict]) -> pd.DataFrame:
    """Converte i record Airtable in DataFrame pulito e tipizzato."""
    rows = []
    for rec in records:
        fields = {k: _flatten(v) for k, v in rec.get("fields", {}).items()}
        fields["_record_id"] = rec.get("id")
        rows.append(fields)

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    # ------------------------------------------------------------------
    # Risoluzione tollerante dei nomi colonna: se il campo Airtable
    # differisce solo per maiuscole/spazi/punteggiatura dal nome atteso
    # (es. "Sub Categoria" vs "Subcategoria"), viene rinominato.
    # ------------------------------------------------------------------
    def _norm(name: str) -> str:
        return re.sub(r"[^a-z0-9]", "", str(name).lower())

    expected = set(FILTER_COLS + ANALYSIS_COLS + EXTRA_CATEGORICAL)
    norm_to_actual = {}
    for c in df.columns:
        norm_to_actual.setdefault(_norm(c), c)
    renames = {}
    for col in expected:
        if col not in df.columns:
            actual = norm_to_actual.get(_norm(col))
            if actual and actual not in expected:
                renames[actual] = col
    if renames:
        df = df.rename(columns=renames)

    # Valute e percentuali -> float
    for col in CURRENCY_COLS:
        if col in df.columns:
            df[col] = df[col].map(_parse_currency)
    for col in PERCENT_COLS:
        if col in df.columns:
            df[col] = df[col].map(_parse_percent)
    for col in NUMERIC_COLS:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Dimensioni categoriche: stringhe pulite, i vuoti diventano etichetta unica
    for col in set(FILTER_COLS + ANALYSIS_COLS + EXTRA_CATEGORICAL):
        if col not in df.columns:
            df[col] = MISSING_LABEL  # campo assente in Airtable
        df[col] = (
            df[col]
            .astype("string")
            .str.strip()
            .replace({"": None})
            .fillna(MISSING_LABEL)
        )

    # Ordinamento cronologico del Mese (es. 'GEN 2027')
    if "Mese" in df.columns:
        mesi_it = {
            "GEN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAG": 5, "GIU": 6,
            "LUG": 7, "AGO": 8, "SET": 9, "OTT": 10, "NOV": 11, "DIC": 12,
        }

        def _mese_key(m: str):
            try:
                nome, anno = str(m).split()
                return int(anno) * 100 + mesi_it.get(nome.upper(), 0)
            except (ValueError, AttributeError):
                return 10**9  # 'Non specificato' in fondo

        def _mese_abs(m: str):
            """Indice assoluto del mese (anno*12+mese) per calcolare distanze."""
            try:
                nome, anno = str(m).split()
                mese_num = mesi_it.get(nome.upper())
                if mese_num is None:
                    return float("nan")
                return int(anno) * 12 + mese_num
            except (ValueError, AttributeError):
                return float("nan")

        df["_mese_order"] = df["Mese"].map(_mese_key)
        df["_mese_abs"] = df["Mese"].map(_mese_abs)

    return df


def load_data() -> pd.DataFrame:
    """Entry point: scarica da Airtable e restituisce il DataFrame pulito."""
    return records_to_dataframe(fetch_records())


def field_diagnostics(df: pd.DataFrame) -> pd.DataFrame:
    """Per ogni colonna attesa: se è arrivata da Airtable e con quanti valori."""
    expected = FILTER_COLS + ["Subcategoria"] + ANALYSIS_COLS
    rows = []
    for col in expected:
        present = col in df.columns
        valorizzati = 0
        esempio = ""
        if present:
            non_missing = df[col][df[col] != MISSING_LABEL]
            valorizzati = int(len(non_missing))
            esempio = str(non_missing.iloc[0]) if valorizzati else ""
        rows.append(
            {
                "Campo atteso": col,
                "Ricevuto da Airtable": "sì" if present and valorizzati else "NO",
                "Record valorizzati": valorizzati,
                "Esempio": esempio,
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    data = load_data()
    print(f"Caricati {len(data)} record, {len(data.columns)} colonne.")
    print(data.head())