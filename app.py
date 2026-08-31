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
import streamlit.components.v1 as components

from connection import (
    ANALYSIS_COLS,
    FILTER_COLS,
    MISSING_LABEL,
    field_diagnostics,
    load_benchmark_raw,
    load_data,
)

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
        xaxis=dict(showgrid=False, linecolor=BORDER, ticks="outside", tickcolor=BORDER, fixedrange=True),
        yaxis=dict(gridcolor=BORDER, griddash="dot", zeroline=False, fixedrange=True),
        dragmode=False,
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

    /* ---- filtri: barra sticky e compatta ---- */
    /* lo sticky funziona solo se nessun antenato taglia l'overflow */
    [data-testid="stMainBlockContainer"], .block-container,
    div[data-testid="stVerticalBlock"],
    div[data-testid="stVerticalBlockBorderWrapper"] {{ overflow: visible !important; }}
    /* Streamlit avvolge il container in un wrapper alto quanto il contenuto:
       lo sticky va sul wrapper, non sul blocco interno con la classe st-key */
    div[data-testid="stVerticalBlockBorderWrapper"]:has(.st-key-filterbar),
    div[data-testid="stVerticalBlockBorderWrapper"]:has(div[class*="st-key-filterbar"]) {{
        position: sticky !important; top: 0; z-index: 999;
        background: {PAPER};
        border-bottom: 1px solid {BORDER};
        padding: 6px 8px 8px 8px; margin: 0 -8px;
    }}
    div[class*="st-key-filterbar"] [data-testid="stHorizontalBlock"] {{ gap: 8px; }}
    div[class*="st-key-filterbar"] [data-testid="stVerticalBlock"] {{ gap: 4px; }}
    div[class*="st-key-filterbar"] .filterbar-title {{
        font-size: 10px; letter-spacing: .16em; text-transform: uppercase;
        color: {INK_SOFT}; font-weight: 700; margin: 0 0 2px 0;
    }}
    .stMultiSelect label {{
        font-size: 10px !important; text-transform: uppercase; letter-spacing: .08em;
        font-weight: 700 !important; color: {INK_SOFT} !important;
        margin-bottom: 0 !important; min-height: 0 !important;
    }}
    .stMultiSelect [data-baseweb="select"] > div {{
        background: {SURFACE}; border-color: {BORDER}; border-radius: 6px;
        font-size: 12px; min-height: 30px; max-height: 30px; overflow-y: auto;
    }}
    .stMultiSelect [data-baseweb="tag"] {{
        background: {PRIMARY} !important; border-radius: 4px;
        height: 18px; font-size: 11px;
    }}
    div[class*="st-key-filterbar"] .stButton > button {{
        padding: 4px 10px; font-size: 11px; min-height: 30px;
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
# FILTRI ORIZZONTALI (barra sticky compatta)
# ===========================================================================
def sorted_options(frame: pd.DataFrame, col: str) -> list[str]:
    if col == "Mese" and "_mese_order" in frame.columns:
        return (
            frame[[col, "_mese_order"]]
            .drop_duplicates()
            .sort_values("_mese_order")[col]
            .tolist()
        )
    return sorted(frame[col].dropna().unique().tolist())


def cascaded_options(
    frame: pd.DataFrame, col: str, all_cols: list[str], key_prefix: str
) -> list[str]:
    """Opzioni a cascata: il filtro `col` mostra solo i valori compatibili
    con le selezioni correnti di tutti gli ALTRI filtri (cross-filtering)."""
    sub = frame
    for other in all_cols:
        if other == col:
            continue
        chosen = st.session_state.get(f"{key_prefix}{other}", [])
        if chosen:
            sub = sub[sub[other].isin(chosen)]
    return sorted_options(sub, col)


def sanitize_selection(key: str, options: list[str]) -> None:
    """Rimuove dalla selezione salvata i valori non più tra le opzioni,
    per evitare errori del widget quando la cascata restringe le scelte."""
    current = st.session_state.get(key, [])
    valid = [v for v in current if v in options]
    if valid != current:
        st.session_state[key] = valid


def _mark_last_filter(state_key: str, key: str) -> None:
    """Callback: registra quale filtro è stato toccato per ultimo."""
    st.session_state[state_key] = key


def render_cascaded_filter(
    frame: pd.DataFrame, name: str, all_cols: list[str],
    key_prefix: str, last_key: str,
) -> list[str]:
    """Multiselect a cascata con priorità all'ultimo filtro modificato.

    Regole:
    - le opzioni sono i valori compatibili con gli ALTRI filtri;
    - il filtro toccato per ultimo non viene mai sanificato (la sua selezione
      è autorevole): sono gli altri ad adeguarsi, evitando che la nuova
      selezione dell'utente venga cancellata da selezioni ormai stantie;
    - la selezione corrente è sempre inclusa tra le opzioni, così il widget
      non va mai in errore.
    """
    key = f"{key_prefix}{name}"
    pure = cascaded_options(frame, name, all_cols, key_prefix)
    if st.session_state.get(last_key) != key:
        sanitize_selection(key, pure)
    current = st.session_state.get(key, [])
    options = pure + [v for v in current if v not in pure]
    return st.multiselect(
        name, options=options, placeholder="Tutti", key=key,
        on_change=_mark_last_filter, args=(last_key, key),
    )


def _reset_filters() -> None:
    for name in FILTER_COLS:
        st.session_state[f"filtro_{name}"] = []


# Inizializza lo stato dei filtri PRIMA di creare i widget (pattern canonico:
# mai passare `default` a un widget con `key`, altrimenti in caso di opzioni
# che cambiano — la cascata — il default può sovrascrivere lo stato)
for _name in FILTER_COLS:
    st.session_state.setdefault(f"filtro_{_name}", [])

selections: dict[str, list[str]] = {}
filterbar = st.container(key="filterbar")
with filterbar:
    st.markdown('<div class="filterbar-title">Filtri · selezione vuota = tutte le voci · le opzioni si adattano agli altri filtri</div>', unsafe_allow_html=True)
    row1 = st.columns(5)
    for st_col, name in zip(row1, FILTER_COLS[:5]):
        with st_col:
            selections[name] = render_cascaded_filter(
                df, name, FILTER_COLS, "filtro_", "_last_filter_top"
            )
    row2 = st.columns([1, 1, 1, 1, 1])
    for st_col, name in zip(row2[:4], FILTER_COLS[5:]):
        with st_col:
            selections[name] = render_cascaded_filter(
                df, name, FILTER_COLS, "filtro_", "_last_filter_top"
            )
    with row2[4]:
        st.markdown('<div style="height:18px"></div>', unsafe_allow_html=True)
        st.button("✕ Azzera filtri", on_click=_reset_filters, use_container_width=True)

fdf = df.copy()
for name, chosen in selections.items():
    if chosen:
        fdf = fdf[fdf[name].isin(chosen)]

# --- Sticky via JavaScript: individua la barra nel DOM reale e la aggancia in alto.
# Robusto rispetto a versione di Streamlit e struttura dei wrapper interni.
components.html(
    """
    <script>
    const doc = window.parent.document;
    function applySticky() {
        const inner = doc.querySelector('[class*="st-key-filterbar"]');
        if (!inner) return;
        // il nodo da rendere sticky è il wrapper più esterno del container
        const wrapper = inner.closest('[data-testid="stVerticalBlockBorderWrapper"]') || inner;
        if (wrapper.dataset.stickyApplied !== "1") {
            wrapper.style.position = "sticky";
            wrapper.style.top = "0px";
            wrapper.style.zIndex = "999";
            wrapper.style.background = "#FAFAF7";
            wrapper.style.borderBottom = "1px solid #E7E4DC";
            wrapper.dataset.stickyApplied = "1";
        }
        // nessun antenato deve tagliare l'overflow, altrimenti lo sticky si spegne
        let node = wrapper.parentElement;
        while (node && node.tagName !== "SECTION" && node !== doc.body) {
            const ov = window.parent.getComputedStyle(node).overflow;
            if (ov !== "visible") node.style.overflow = "visible";
            node = node.parentElement;
        }
    }
    applySticky();
    // Streamlit ridisegna il DOM a ogni interazione: riapplica quando serve
    const obs = new MutationObserver(() => applySticky());
    obs.observe(doc.body, { childList: true, subtree: true });
    </script>
    """,
    height=0,
)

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
# FATTURATO 2027 · TABELLA OBIETTIVO PROGRAMMATO (pari pari)
# ===========================================================================
section("Obiettivo Programmato 2027")


@st.cache_data(ttl=600, show_spinner="Caricamento tabella\u2026")
def get_benchmark_raw() -> pd.DataFrame:
    return load_benchmark_raw()


try:
    bench_raw = get_benchmark_raw()
    if bench_raw.empty:
        st.warning("La tabella Obiettivo Programmato 2027 non contiene record.")
    else:
        st.dataframe(bench_raw, use_container_width=True, hide_index=True)
except Exception as exc:  # noqa: BLE001
    st.info(f"Tabella non disponibile: {exc}")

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


tab_cat, tab_subcat, tab_tipo, tab_leader = st.tabs(
    ["Categoria", "Subcategoria", "Tipo Offerta", "Offer Leader"]
)
with tab_cat:
    show_metric_block(fdf, "Categoria")
with tab_subcat:
    show_metric_block(fdf, "Subcategoria")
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

with st.expander("Diagnostica campi Airtable"):
    st.caption(
        "Controllo di allineamento tra i nomi campo attesi dalla dashboard e quelli ricevuti da Airtable. "
        "Se un campo risulta \u201cNO\u201d ma esiste in tabella, il nome in Airtable differisce da quello atteso: "
        "correggilo in Airtable o segnalamelo. Dopo modifiche ai campi in Airtable, premi \u201cAggiorna dati\u201d "
        "in alto per svuotare la cache."
    )
    st.dataframe(field_diagnostics(df), use_container_width=True, hide_index=True)


# ===========================================================================
# AREA CONTROLLI · filtri dedicati e indipendenti da quelli in alto
# ===========================================================================
st.markdown("<br><br>", unsafe_allow_html=True)
st.markdown(
    """
    <div class="brand-band">
      <div>
        <div class="brand-eyebrow">Verifiche · Pianificazione</div>
        <div class="brand-title">Area controlli</div>
      </div>
      <div class="brand-meta">FILTRI DEDICATI · INDIPENDENTI DALLA DASHBOARD</div>
    </div>
    """,
    unsafe_allow_html=True,
)

CONTROL_FILTER_COLS = ["Mese", "Settore", "Reparto", "Categoria", "Subcategoria", "Offer Leader"]


def _reset_control_filters() -> None:
    for name in CONTROL_FILTER_COLS:
        st.session_state[f"ctrl_filtro_{name}"] = []


for _name in CONTROL_FILTER_COLS:
    st.session_state.setdefault(f"ctrl_filtro_{_name}", [])

ctrl_selections: dict[str, list[str]] = {}
ctrl_cols = st.columns([1, 1, 1, 1, 1, 1, 0.8])
for st_col, name in zip(ctrl_cols[:6], CONTROL_FILTER_COLS):
    with st_col:
        ctrl_selections[name] = render_cascaded_filter(
            df, name, CONTROL_FILTER_COLS, "ctrl_filtro_", "_last_filter_ctrl"
        )
with ctrl_cols[6]:
    st.markdown('<div style="height:18px"></div>', unsafe_allow_html=True)
    st.button("✕ Azzera", on_click=_reset_control_filters, use_container_width=True, key="ctrl_reset")

cdf = df.copy()
for name, chosen in ctrl_selections.items():
    if chosen:
        cdf = cdf[cdf[name].isin(chosen)]

if cdf.empty:
    st.warning("Nessuna prestazione corrisponde ai filtri dell'area controlli.")
    st.stop()  # l'area controlli è l'ultima sezione: fermarsi qui è sicuro

st.markdown("<br>", unsafe_allow_html=True)

# ===========================================================================
# MATRICE CATEGORIA × MESE (conteggio SKU)
# ===========================================================================
section(
    "Matrice Categoria × Mese",
    "Numero di SKU (prestazioni) per ogni combinazione: le celle più scure indicano più SKU, "
    "il trattino indica assenza. La colonna \u201cMesi presenti\u201d mostra la copertura di ogni categoria.",
)


def category_month_matrix(frame: pd.DataFrame) -> pd.DataFrame:
    """Tabella a doppia entrata: righe Categoria, colonne Mese, valori = n. SKU."""
    mesi_ordinati = (
        frame[["Mese", "_mese_order"]]
        .drop_duplicates()
        .sort_values("_mese_order")["Mese"]
        .tolist()
    )
    pivot = frame.pivot_table(
        index="Categoria",
        columns="Mese",
        values="_record_id",
        aggfunc="count",
        fill_value=0,
    ).reindex(columns=mesi_ordinati, fill_value=0)

    pivot["Mesi presenti"] = (pivot[mesi_ordinati] > 0).sum(axis=1)
    pivot["Totale"] = pivot[mesi_ordinati].sum(axis=1)
    pivot = pivot.sort_values("Totale", ascending=False)

    totale_row = pivot[mesi_ordinati].sum().to_frame().T
    totale_row.index = ["TOTALE"]
    totale_row["Mesi presenti"] = (totale_row[mesi_ordinati] > 0).sum(axis=1)
    totale_row["Totale"] = totale_row[mesi_ordinati].sum(axis=1)
    return pd.concat([pivot, totale_row]), mesi_ordinati


def style_matrix(matrix: pd.DataFrame, mesi: list[str]):
    """Heatmap petrolio senza dipendenze extra: intensità proporzionale al valore."""
    body = matrix.loc[matrix.index != "TOTALE", mesi]
    vmax = max(int(body.to_numpy().max()), 1)

    def cell_style(val, is_month_col: bool, is_total_row: bool):
        if is_total_row:
            return f"background-color: {INK}; color: white; font-weight: 700;"
        if not is_month_col:
            return f"background-color: {PAPER}; font-weight: 700;"
        if val == 0:
            return f"color: {BORDER};"
        t = min(val / vmax, 1.0)
        # interpolazione bianco -> petrolio (#155E63)
        r = int(255 + (0x15 - 255) * t)
        g = int(255 + (0x5E - 255) * t)
        b = int(255 + (0x63 - 255) * t)
        text = "white" if t > 0.55 else INK
        return f"background-color: rgb({r},{g},{b}); color: {text}; font-weight: 600;"

    def apply_styles(df_: pd.DataFrame) -> pd.DataFrame:
        styles = pd.DataFrame("", index=df_.index, columns=df_.columns)
        for row in df_.index:
            for col in df_.columns:
                styles.loc[row, col] = cell_style(
                    df_.loc[row, col], col in mesi, row == "TOTALE"
                )
        return styles

    return (
        matrix.style.apply(apply_styles, axis=None)
        .format(lambda v: "—" if v == 0 else f"{int(v)}")
    )


matrix, mesi_ordinati = category_month_matrix(cdf)
st.dataframe(style_matrix(matrix, mesi_ordinati), use_container_width=True)

n_cat = len(matrix) - 1
sempre_presenti = matrix.loc[
    (matrix.index != "TOTALE") & (matrix["Mesi presenti"] == len(mesi_ordinati))
].index.tolist()
if sempre_presenti:
    st.markdown(
        f'<div class="insight">Su {fmt_int(n_cat)} categorie, <b>{fmt_int(len(sempre_presenti))}</b> '
        f"sono presenti in tutti i {fmt_int(len(mesi_ordinati))} mesi in vista: "
        f"{', '.join(sempre_presenti)}.</div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown(
        f'<div class="insight">Nessuna delle {fmt_int(n_cat)} categorie è presente in tutti '
        f"i {fmt_int(len(mesi_ordinati))} mesi in vista.</div>",
        unsafe_allow_html=True,
    )
st.download_button(
    "Scarica matrice Categoria × Mese",
    data=matrix.to_csv().encode("utf-8"),
    file_name="matrice_categoria_mese.csv",
    mime="text/csv",
)

st.markdown("<br>", unsafe_allow_html=True)


# ===========================================================================
# CONTROLLO SOVRAPPOSIZIONI (similarità semantica)
# ===========================================================================
section(
    "Controllo sovrapposizioni",
    "Rileva articoli uguali o simili proposti nei mesi precedenti "
    "(es. \u201cborraccia gatto\u201d vs \u201cborraccia sport\u201d, ma anche sinonimi). "
    "Il confronto usa embeddings AI multilingua e obbedisce ai filtri di quest'area, non a quelli in alto.",
)

c_win, c_thr, c_same, c_info = st.columns([1, 1, 0.9, 1.4], vertical_alignment="center")
with c_win:
    window_months = st.slider(
        "Finestra di controllo (mesi precedenti)", min_value=1, max_value=6, value=2,
        key="overlap_window",
    )
with c_thr:
    threshold_pct = st.slider(
        "Soglia di similarità (%)", min_value=50, max_value=95, value=75, step=5,
        key="overlap_threshold",
        help="Più alta = solo articoli quasi identici. Più bassa = anche somiglianze generiche.",
    )
with c_same:
    include_same_month = st.toggle(
        "Includi stesso mese", value=True, key="overlap_same_month",
        help="Segnala anche articoli uguali o simili proposti nello stesso mese.",
    )
with c_info:
    st.caption(
        "Il primo avvio scarica il modello di embeddings (~120 MB), poi tutto gira in locale. "
        "Ogni articolo è confrontato con quelli dei mesi precedenti nella finestra scelta"
        " e, se attivo, con quelli dello stesso mese."
    )


@st.cache_resource(show_spinner="Caricamento modello di similarità…")
def _load_similarity_module():
    from similarity import build_item_text, embed_texts, find_conflicts  # import pigro

    return build_item_text, embed_texts, find_conflicts


@st.cache_data(show_spinner="Calcolo embeddings degli articoli…")
def _compute_embeddings(texts: tuple[str, ...]):
    _, embed_texts, _ = _load_similarity_module()
    return embed_texts(list(texts))


try:
    build_item_text, _, find_conflicts = _load_similarity_module()

    sim_df = cdf.copy()
    sim_df["_item_text"] = sim_df.apply(build_item_text, axis=1)
    embeddings = _compute_embeddings(tuple(sim_df["_item_text"].tolist()))

    conflicts = find_conflicts(
        sim_df, embeddings,
        window_months=window_months,
        threshold=threshold_pct / 100,
        include_same_month=include_same_month,
    )

    n_senza_testo = int((sim_df["_item_text"].str.len() == 0).sum())
    if conflicts.empty:
        st.success(
            f"Nessuna sovrapposizione trovata con i parametri attuali "
            f"(finestra {window_months} mesi, soglia {threshold_pct}%"
            + (", stesso mese incluso" if include_same_month else "")
            + ")."
            + (f" {fmt_int(n_senza_testo)} prestazioni senza descrizione sono state escluse dal controllo." if n_senza_testo else "")
        )
    else:
        n_articoli = conflicts["_record_id"].nunique()
        n_same = int((conflicts["Tipo"] == "Stesso mese").sum())
        n_prev = int((conflicts["Tipo"] == "Mese precedente").sum())
        st.markdown(
            f'<div class="insight">Trovate <b>{fmt_int(len(conflicts))} sovrapposizioni</b> '
            f"({fmt_int(n_same)} nello stesso mese, {fmt_int(n_prev)} rispetto ai mesi precedenti) "
            f"che coinvolgono {fmt_int(n_articoli)} articoli, con similarità ≥ {threshold_pct}%.</div>",
            unsafe_allow_html=True,
        )
        st.dataframe(
            conflicts.drop(columns=["_record_id"]),
            use_container_width=True,
            hide_index=True,
            column_config={
                "Similarità": st.column_config.ProgressColumn(
                    "Similarità", format="%.1f%%", min_value=0, max_value=100
                ),
            },
        )
        st.download_button(
            "Scarica report sovrapposizioni",
            data=conflicts.drop(columns=["_record_id"]).to_csv(index=False).encode("utf-8"),
            file_name="sovrapposizioni.csv",
            mime="text/csv",
        )
except ImportError:
    st.warning(
        "Per il controllo sovrapposizioni serve la libreria `sentence-transformers`. "
        "Installala con: `pip install sentence-transformers` e riavvia l'app."
    )
except Exception as exc:  # noqa: BLE001
    st.error(f"Controllo sovrapposizioni non disponibile: {exc}")

st.markdown("<br>", unsafe_allow_html=True)


# ===========================================================================
# RIPETIZIONE SUBCATEGORIE NEI MESI RECENTI
# ===========================================================================
section(
    "Ripetizione subcategorie",
    "Controllo esatto (senza AI): segnala le subcategorie proposte in un mese che erano già "
    "presenti nei mesi immediatamente precedenti. Obbedisce ai filtri di quest'area, non a quelli in alto.",
)

c_swin, c_sinfo = st.columns([1, 3], vertical_alignment="center")
with c_swin:
    subcat_window = st.slider(
        "Mesi precedenti da controllare", min_value=1, max_value=6, value=3,
        key="subcat_window",
    )
with c_sinfo:
    st.caption(
        "Esempio: con finestra 3, una subcategoria proposta a MAG viene segnalata se era "
        "già in offerta a FEB, MAR o APR. Le prestazioni senza subcategoria sono escluse."
    )


def subcat_repetitions(frame: pd.DataFrame, window: int) -> pd.DataFrame:
    """Coppie (subcategoria, mese) che ripetono la stessa subcategoria di mesi precedenti."""
    base = frame[(frame["Subcategoria"] != MISSING_LABEL) & frame["_mese_abs"].notna()]
    if base.empty:
        return pd.DataFrame()
    per_mese = (
        base.groupby(["Subcategoria", "Mese", "_mese_abs"])
        .agg(SKU=("_record_id", "count"), Venduto=("Valore del venduto", "sum"))
        .reset_index()
    )
    rows = []
    for subcat, grp in per_mese.groupby("Subcategoria"):
        grp = grp.sort_values("_mese_abs")
        for _, cur in grp.iterrows():
            prev = grp[
                (grp["_mese_abs"] < cur["_mese_abs"])
                & (grp["_mese_abs"] >= cur["_mese_abs"] - window)
            ]
            if not prev.empty:
                rows.append(
                    {
                        "Subcategoria": subcat,
                        "Mese": cur["Mese"],
                        "SKU nel mese": int(cur["SKU"]),
                        "Già presente in": ", ".join(prev["Mese"].tolist()),
                        "SKU nei mesi precedenti": int(prev["SKU"].sum()),
                        "Mesi ripetuti": len(prev),
                    }
                )
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows).sort_values(
        ["Mesi ripetuti", "SKU nel mese"], ascending=False
    ).reset_index(drop=True)


rep = subcat_repetitions(cdf, subcat_window)
n_subcat_note = int((cdf["Subcategoria"] == MISSING_LABEL).sum())
if rep.empty:
    st.success(
        f"Nessuna subcategoria si ripete rispetto ai {subcat_window} mesi precedenti."
        + (f" ({fmt_int(n_subcat_note)} prestazioni senza subcategoria escluse dal controllo.)" if n_subcat_note else "")
    )
else:
    st.markdown(
        f'<div class="insight"><b>{fmt_int(rep["Subcategoria"].nunique())} subcategorie</b> '
        f"si ripetono rispetto ai {subcat_window} mesi precedenti, "
        f"per un totale di {fmt_int(len(rep))} occorrenze mese-su-mese.</div>",
        unsafe_allow_html=True,
    )
    st.dataframe(
        rep,
        use_container_width=True,
        hide_index=True,
        column_config={
            "SKU nel mese": st.column_config.NumberColumn(format="%d"),
            "SKU nei mesi precedenti": st.column_config.NumberColumn(format="%d"),
            "Mesi ripetuti": st.column_config.NumberColumn(format="%d"),
        },
    )
    st.download_button(
        "Scarica report ripetizioni subcategorie",
        data=rep.to_csv(index=False).encode("utf-8"),
        file_name="ripetizioni_subcategorie.csv",
        mime="text/csv",
    )

    # ------------------------------------------------------------------
    # Prodotti coinvolti nelle subcategorie che si sovrappongono
    # ------------------------------------------------------------------
    st.markdown(
        '<div class="section-sub" style="margin-top:14px;">'
        "<b>Prodotti coinvolti</b> · le prestazioni delle subcategorie segnalate, "
        "per verificare di quali articoli si tratta.</div>",
        unsafe_allow_html=True,
    )
    subcat_coinvolte = sorted(rep["Subcategoria"].unique().tolist())
    st.session_state.setdefault("subcat_inspect", [])
    st.session_state["subcat_inspect"] = [
        v for v in st.session_state["subcat_inspect"] if v in subcat_coinvolte
    ]
    subcat_scelte = st.multiselect(
        "Subcategorie da ispezionare",
        options=subcat_coinvolte,
        placeholder="Tutte quelle segnalate",
        key="subcat_inspect",
    )
    target = subcat_scelte or subcat_coinvolte
    prod_cols = [
        c for c in [
            "Subcategoria", "Mese", "Nome Iniziativa", "Descrizione Prestazione",
            "Categoria", "Tipo Offerta", "Offer Leader", "Prezzo Vendita",
            "Valore del venduto",
        ] if c in cdf.columns
    ]
    prodotti = (
        cdf[cdf["Subcategoria"].isin(target)]
        .sort_values(["Subcategoria", "_mese_order"])[prod_cols]
    )
    st.dataframe(
        prodotti,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Prezzo Vendita": st.column_config.NumberColumn(format="€ %.2f"),
            "Valore del venduto": st.column_config.NumberColumn(format="€ %.0f"),
        },
    )
    prodotti_tutti = (
        cdf[cdf["Subcategoria"].isin(subcat_coinvolte)]
        .sort_values(["Subcategoria", "_mese_order"])[prod_cols]
    )
    st.download_button(
        f"Scarica CSV prodotti delle subcategorie sovrapposte ({fmt_int(len(prodotti_tutti))} prestazioni)",
        data=prodotti_tutti.to_csv(index=False).encode("utf-8"),
        file_name="prodotti_subcategorie_sovrapposte.csv",
        mime="text/csv",
    )

st.markdown("<br>", unsafe_allow_html=True)