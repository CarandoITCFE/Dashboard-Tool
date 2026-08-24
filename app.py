"""
app.py
------
Dashboard Streamlit collegata ad Airtable — tabella "Fatti (Draft)".
Versione con design system dedicato (palette, tipografia, KPI card, template grafici).

Avvio:
    streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from connection import ANALYSIS_COLS, FILTER_COLS, MISSING_LABEL, load_data

# ===========================================================================
# DESIGN SYSTEM
# ===========================================================================
INK = "#1C2B33"        # testo principale
INK_SOFT = "#5C6B73"   # testo secondario
PAPER = "#FAFAF7"      # sfondo pagina
SURFACE = "#FFFFFF"    # card
BORDER = "#E7E4DC"     # bordi sottili
PRIMARY = "#155E63"    # petrolio
ACCENT = "#C75B12"     # rame (solo per evidenziare)

CHART_PALETTE = [
    "#155E63", "#C75B12", "#5C6B73", "#7A8B4C",
    "#8C4A5E", "#B29B5B", "#3D6B8E", "#9A5B3C",
]

pio.templates["fatti"] = go.layout.Template(
    layout=go.Layout(
        font=dict(family="Manrope, sans-serif", size=13, color=INK),
        title=dict(font=dict(family="Manrope, sans-serif", size=15, color=INK), x=0, xanchor="left"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=CHART_PALETTE,
        margin=dict(l=10, r=10, t=48, b=10),
        xaxis=dict(showgrid=False, linecolor=BORDER, ticks="outside", tickcolor=BORDER),
        yaxis=dict(gridcolor=BORDER, griddash="dot", zeroline=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hoverlabel=dict(font_family="Manrope, sans-serif"),
    )
)
pio.templates.default = "fatti"
PLOTLY_CONFIG = {"displayModeBar": False}

st.set_page_config(page_title="Fatti (Draft) · Dashboard", page_icon="▦", layout="wide")

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@400;500;600&display=swap');

    html, body, [class*="css"], .stApp {{
        font-family: 'Manrope', sans-serif;
        color: {INK};
    }}
    .stApp {{ background: {PAPER}; }}
    #MainMenu, footer, header[data-testid="stHeader"] {{ visibility: hidden; height: 0; }}
    .block-container {{ padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1400px; }}

    /* ---- header ---- */
    .brand-band {{
        border-bottom: 3px solid {INK};
        padding-bottom: 14px; margin-bottom: 6px;
        display: flex; align-items: baseline; justify-content: space-between; flex-wrap: wrap;
    }}
    .brand-eyebrow {{
        font-size: 11px; letter-spacing: .18em; text-transform: uppercase;
        color: {ACCENT}; font-weight: 700; margin-bottom: 2px;
    }}
    .brand-title {{ font-size: 30px; font-weight: 800; letter-spacing: -.02em; margin: 0; }}
    .brand-meta {{
        font-family: 'IBM Plex Mono', monospace; font-size: 12px; color: {INK_SOFT};
    }}

    /* ---- section headers ---- */
    .section-head {{
        display: flex; align-items: baseline; gap: 12px;
        margin: 8px 0 4px 0;
    }}
    .section-title {{ font-size: 17px; font-weight: 800; letter-spacing: -.01em; }}
    .section-rule {{ flex: 1; border-bottom: 1px solid {BORDER}; transform: translateY(-4px); }}
    .section-sub {{ font-size: 12.5px; color: {INK_SOFT}; margin-bottom: 10px; }}

    /* ---- KPI cards ---- */
    .kpi-row {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 14px; }}
    @media (max-width: 1100px) {{ .kpi-row {{ grid-template-columns: repeat(2, 1fr); }} }}
    .kpi-card {{
        background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 10px;
        padding: 16px 18px 14px 18px; position: relative; overflow: hidden;
    }}
    .kpi-card::before {{
        content: ''; position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
        background: {PRIMARY};
    }}
    .kpi-card.accent::before {{ background: {ACCENT}; }}
    .kpi-label {{
        font-size: 10.5px; letter-spacing: .14em; text-transform: uppercase;
        color: {INK_SOFT}; font-weight: 700; margin-bottom: 6px;
    }}
    .kpi-value {{
        font-family: 'IBM Plex Mono', monospace; font-size: 26px; font-weight: 600;
        letter-spacing: -.02em; line-height: 1.1;
    }}
    .kpi-unit {{ font-size: 13px; color: {INK_SOFT}; font-weight: 500; }}

    /* ---- filtri ---- */
    .stMultiSelect label {{
        font-size: 11px !important; text-transform: uppercase; letter-spacing: .1em;
        font-weight: 700 !important; color: {INK_SOFT} !important;
    }}
    .stMultiSelect [data-baseweb="select"] > div {{
        background: {SURFACE}; border-color: {BORDER}; border-radius: 8px;
        font-size: 13px;
    }}
    .stMultiSelect [data-baseweb="tag"] {{
        background: {PRIMARY} !important; border-radius: 6px;
    }}

    /* ---- tabs ---- */
    .stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 1px solid {BORDER}; }}
    .stTabs [data-baseweb="tab"] {{
        font-weight: 700; font-size: 13.5px; color: {INK_SOFT};
        padding: 8px 18px; border-radius: 8px 8px 0 0;
    }}
    .stTabs [aria-selected="true"] {{ color: {PRIMARY} !important; }}
    .stTabs [data-baseweb="tab-highlight"] {{ background-color: {PRIMARY}; height: 3px; }}

    /* ---- expander / card contenitori ---- */
    details[data-testid="stExpander"] {{
        background: {SURFACE}; border: 1px solid {BORDER} !important; border-radius: 10px;
    }}
    details[data-testid="stExpander"] summary {{ font-weight: 700; font-size: 14px; }}

    /* ---- bottoni ---- */
    .stButton > button, .stDownloadButton > button {{
        background: {INK}; color: #fff; border: none; border-radius: 8px;
        font-weight: 700; font-size: 13px; padding: 8px 16px;
    }}
    .stButton > button:hover, .stDownloadButton > button:hover {{ background: {PRIMARY}; color: #fff; }}

    /* ---- dataframe ---- */
    [data-testid="stDataFrame"] {{ border: 1px solid {BORDER}; border-radius: 10px; }}

    /* ---- nota di sintesi ---- */
    .insight {{
        border-left: 3px solid {ACCENT}; background: {SURFACE};
        border-top: 1px solid {BORDER}; border-right: 1px solid {BORDER}; border-bottom: 1px solid {BORDER};
        border-radius: 0 10px 10px 0; padding: 12px 16px; font-size: 13.5px;
        color: {INK}; margin-top: 2px;
    }}
    .insight b {{ color: {PRIMARY}; }}
    hr {{ border-color: {BORDER}; }}
    </style>
    """,
    unsafe_allow_html=True,
)


# ===========================================================================
# UTILITÀ
# ===========================================================================
@st.cache_data(ttl=600, show_spinner="Caricamento dati da Airtable…")
def get_data() -> pd.DataFrame:
    return load_data()


def fmt_eur(x, decimals: int = 2) -> str:
    if pd.isna(x):
        return "—"
    s = f"{x:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"€ {s}"


def fmt_int(x) -> str:
    if pd.isna(x):
        return "—"
    return f"{int(x):,}".replace(",", ".")


def section(title: str, subtitle: str | None = None) -> None:
    st.markdown(
        f'<div class="section-head"><span class="section-title">{title}</span>'
        f'<span class="section-rule"></span></div>'
        + (f'<div class="section-sub">{subtitle}</div>' if subtitle else ""),
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, accent: bool = False) -> str:
    cls = "kpi-card accent" if accent else "kpi-card"
    return f'<div class="{cls}"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>'


# ===========================================================================
# HEADER
# ===========================================================================
col_head, col_btn = st.columns([6, 1], vertical_alignment="bottom")
with col_head:
    st.markdown(
        """
        <div class="brand-band">
          <div>
            <div class="brand-eyebrow">Offerte · Pianificazione commerciale</div>
            <div class="brand-title">Fatti (Draft)</div>
          </div>
          <div class="brand-meta">FONTE: AIRTABLE · CACHE 10 MIN</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
with col_btn:
    if st.button("↻ Aggiorna dati", use_container_width=True):
        get_data.clear()
        st.rerun()

try:
    df = get_data()
except Exception as exc:  # noqa: BLE001
    st.error(f"Connessione ad Airtable non riuscita: {exc}. Verifica le credenziali nel file .env e riprova.")
    st.stop()

if df.empty:
    st.warning("La tabella non contiene record.")
    st.stop()

# ===========================================================================
# FILTRI ORIZZONTALI
# ===========================================================================
section("Filtri", "Selezione vuota = tutte le voci. I filtri si combinano tra loro.")


def sorted_options(frame: pd.DataFrame, col: str) -> list[str]:
    if col == "Mese" and "_mese_order" in frame.columns:
        return (
            frame[[col, "_mese_order"]]
            .drop_duplicates()
            .sort_values("_mese_order")[col]
            .tolist()
        )
    return sorted(frame[col].dropna().unique().tolist())


selections: dict[str, list[str]] = {}
for row_cols in (FILTER_COLS[:5], FILTER_COLS[5:]):
    st_cols = st.columns(len(row_cols))
    for st_col, name in zip(st_cols, row_cols):
        with st_col:
            selections[name] = st.multiselect(
                name,
                options=sorted_options(df, name),
                default=[],
                placeholder="Tutti",
                key=f"filtro_{name}",
            )

fdf = df.copy()
for name, chosen in selections.items():
    if chosen:
        fdf = fdf[fdf[name].isin(chosen)]

active = sum(1 for v in selections.values() if v)
if fdf.empty:
    st.warning("Nessuna prestazione corrisponde ai filtri selezionati. Rimuovi qualche filtro per ampliare la selezione.")
    st.stop()

st.markdown("<br>", unsafe_allow_html=True)

# ===========================================================================
# KPI
# ===========================================================================
section(
    "Quadro d'insieme",
    f"{fmt_int(len(fdf))} prestazioni su {fmt_int(len(df))} totali · {active} filtri attivi",
)
st.markdown(
    '<div class="kpi-row">'
    + kpi_card("SKU Count · Prestazioni", fmt_int(len(fdf)))
    + kpi_card("Prezzo Medio", fmt_eur(fdf["Prezzo Vendita"].mean()))
    + kpi_card("Fatturato Target Medio", fmt_eur(fdf["Fatturato"].mean(), 0))
    + kpi_card("Valore del Venduto Medio", fmt_eur(fdf["Valore del venduto"].mean(), 0))
    + kpi_card("Valore del Venduto Totale", fmt_eur(fdf["Valore del venduto"].sum(), 0), accent=True)
    + "</div>",
    unsafe_allow_html=True,
)

st.markdown("<br>", unsafe_allow_html=True)

# ===========================================================================
# METRICHE PER DIMENSIONE
# ===========================================================================
section("Metriche per dimensione", "SKU Count, Prezzo Medio, Fatturato Target e Valore del Venduto per Categoria, Tipo Offerta e Offer Leader.")


def metrics_by(frame: pd.DataFrame, dim: str) -> pd.DataFrame:
    return (
        frame.groupby(dim, dropna=False)
        .agg(
            **{
                "SKU COUNT": ("_record_id", "count"),
                "Prezzo Medio": ("Prezzo Vendita", "mean"),
                "Fatturato Target Medio": ("Fatturato", "mean"),
                "Valore del Venduto Medio": ("Valore del venduto", "mean"),
            }
        )
        .reset_index()
        .sort_values("SKU COUNT", ascending=False)
    )


def show_metric_block(frame: pd.DataFrame, dim: str) -> None:
    table = metrics_by(frame, dim)
    c_tab, c_chart = st.columns([1.15, 1])
    with c_tab:
        st.dataframe(
            table,
            use_container_width=True,
            hide_index=True,
            column_config={
                "SKU COUNT": st.column_config.NumberColumn(format="%d"),
                "Prezzo Medio": st.column_config.NumberColumn(format="€ %.2f"),
                "Fatturato Target Medio": st.column_config.NumberColumn(format="€ %.0f"),
                "Valore del Venduto Medio": st.column_config.NumberColumn(format="€ %.0f"),
            },
        )
    with c_chart:
        chart = px.bar(
            table.sort_values("SKU COUNT"),
            y=dim,
            x="SKU COUNT",
            orientation="h",
            text="SKU COUNT",
            title=f"SKU Count per {dim}",
        )
        chart.update_traces(marker_color=PRIMARY, textposition="outside", cliponaxis=False)
        chart.update_layout(showlegend=False, height=max(300, 60 * len(table) + 90), yaxis_title=None)
        st.plotly_chart(chart, use_container_width=True, config=PLOTLY_CONFIG)


tab_cat, tab_tipo, tab_leader = st.tabs(["Categoria", "Tipo Offerta", "Offer Leader"])
with tab_cat:
    show_metric_block(fdf, "Categoria")
with tab_tipo:
    show_metric_block(fdf, "Tipo Offerta")
with tab_leader:
    show_metric_block(fdf, "Offer Leader")

st.markdown("<br>", unsafe_allow_html=True)

# ===========================================================================
# ANALISI DIMENSIONALI
# ===========================================================================
section("Analisi per dimensione", "Composizione delle prestazioni e Valore del Venduto per le leve commerciali principali.")

ANALYSIS_TITLES = {
    "Branded vs Unbranded": "Branded vs Unbranded",
    "Nazionale vs Global": "Nazionale vs Global",
    "servizio": "Servizio",
    "Trigger di acquisto": "Trigger di acquisto",
    "Mod. Espositiva": "Modalità Espositiva",
    "Condizione Reso Coop.ve": "Condizione Reso Coop.ve",
    "Ruolo del prodotto per l'Insegna": "Ruolo Prodotto per l'Insegna",
}


def dimension_analysis(frame: pd.DataFrame, dim: str, title: str) -> None:
    agg = (
        frame.groupby(dim, dropna=False)
        .agg(
            prestazioni=("_record_id", "count"),
            valore_venduto=("Valore del venduto", "sum"),
            prezzo_medio=("Prezzo Vendita", "mean"),
        )
        .reset_index()
        .sort_values("prestazioni", ascending=False)
    )

    c1, c2 = st.columns(2)
    with c1:
        pie = px.pie(agg, names=dim, values="prestazioni", hole=0.55, title="Quota prestazioni")
        pie.update_traces(textinfo="label+percent", textfont_size=12)
        pie.update_layout(height=340, showlegend=False)
        st.plotly_chart(pie, use_container_width=True, config=PLOTLY_CONFIG)
    with c2:
        bar = px.bar(
            agg.sort_values("valore_venduto"),
            y=dim,
            x="valore_venduto",
            orientation="h",
            title="Valore del Venduto (€)",
            text=agg.sort_values("valore_venduto")["valore_venduto"].map(lambda v: fmt_eur(v, 0)),
        )
        bar.update_traces(marker_color=PRIMARY, textposition="outside", cliponaxis=False)
        bar.update_layout(showlegend=False, height=340, yaxis_title=None, xaxis_title=None)
        st.plotly_chart(bar, use_container_width=True, config=PLOTLY_CONFIG)

    top = agg.iloc[0]
    tot_val = agg["valore_venduto"].sum()
    share = (top["valore_venduto"] / tot_val * 100) if tot_val else 0
    missing_row = agg[agg[dim] == MISSING_LABEL]
    note = (
        f" · {fmt_int(missing_row['prestazioni'].iloc[0])} prestazioni senza valore per questo campo"
        if not missing_row.empty
        else ""
    )
    st.markdown(
        f'<div class="insight">La classe più rappresentata è <b>{top[dim]}</b>: '
        f"{fmt_int(top['prestazioni'])} prestazioni, {fmt_eur(top['valore_venduto'], 0)} di venduto "
        f"({share:.0f}% del totale filtrato){note}.</div>",
        unsafe_allow_html=True,
    )


for col_name, nice_title in ANALYSIS_TITLES.items():
    if col_name not in fdf.columns:
        continue
    with st.expander(nice_title, expanded=(col_name in ANALYSIS_COLS[:2])):
        dimension_analysis(fdf, col_name, nice_title)

st.markdown("<br>", unsafe_allow_html=True)

# ===========================================================================
# DETTAGLIO
# ===========================================================================
section("Dettaglio prestazioni")
with st.expander(f"Elenco completo ({fmt_int(len(fdf))} prestazioni filtrate)"):
    detail_cols = [
        "Nome Iniziativa", "Mese", "Tema", "Tipo Offerta", "Offer Leader",
        "Settore", "Reparto", "Categoria", "Nazionale vs Global",
        "Branded vs Unbranded", "Prezzo Vendita", "Fatturato", "Valore del venduto",
    ]
    detail_cols = [c for c in detail_cols if c in fdf.columns]
    st.dataframe(
        fdf[detail_cols],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Prezzo Vendita": st.column_config.NumberColumn(format="€ %.2f"),
            "Fatturato": st.column_config.NumberColumn("Fatturato Target", format="€ %.0f"),
            "Valore del venduto": st.column_config.NumberColumn(format="€ %.0f"),
        },
    )
    st.download_button(
        "Scarica CSV filtrato",
        data=fdf[detail_cols].to_csv(index=False).encode("utf-8"),
        file_name="fatti_draft_filtrato.csv",
        mime="text/csv",
    )


    