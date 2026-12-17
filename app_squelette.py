"""
Observatoire hospitalier - tableau de bord Streamlit sur la couche GOLD (gold.db, lecture seule).

Lancement local :  pip install -r requirements.txt  puis  streamlit run app_squelette.py
"""
import os
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


HERE = Path(__file__).parent
DB_PATH = Path(os.environ.get("GOLD_DB", HERE / "gold.db"))

# ---------------------------------------------------------------------------
# Palette et mise en forme
# ---------------------------------------------------------------------------
INK = "#172033"        # titres
TEXT = "#334155"       # texte des axes
MUTED = "#64748b"      # texte secondaire
GRID = "#e2e8f0"
AXIS = "#94a3b8"
TEAL = "#0f7c86"
NAVY = "#16324f"
CORAL = "#d9573b"
SAND = "#e0a526"
TYPE_COLORS = {"médicament": CORAL, "examen": TEAL, "soin": SAND}
MOIS_LONG = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MOIS_FR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]
PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}


def fr_int(x):
    return f"{int(round(x)):,}".replace(",", "\u202f")


def fr_dec(x, nd=1):
    return f"{x:,.{nd}f}".replace(",", "\u202f").replace(".", ",")


def mois_label(ts, short=True):
    ts = pd.Timestamp(ts)
    return f"{MOIS_FR[ts.month - 1]} {ts.year}" if short else f"{MOIS_LONG[ts.month - 1]} {ts.year}"


@st.cache_resource
def connection():
    uri = "file:" + DB_PATH.resolve().as_posix() + "?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


@st.cache_data(ttl=3600)
def query(sql):
    return pd.read_sql_query(sql, connection())


st.set_page_config(page_title="Observatoire hospitalier", page_icon="✚", layout="wide",
                   initial_sidebar_state="expanded")

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, .stApp, [class*="css"] {{ font-family:'Inter',sans-serif; }}
    .stApp {{ background:#f4f6f9; color:{INK}; }}
    #MainMenu, footer {{ visibility:hidden; }}
    header[data-testid="stHeader"] {{ background:rgba(244,246,249,.92); }}
    .block-container {{ max-width:1450px; padding:3.2rem 1.6rem 3rem; }}
    [data-testid="stSidebar"] {{ background:#13283d; }}
    [data-testid="stSidebar"] h3, [data-testid="stSidebar"] p, [data-testid="stSidebar"] label, [data-testid="stSidebar"] span,
    [data-testid="stSidebar"] div[data-testid="stCaptionContainer"] {{ color:#e8eef5 !important; }}
    [data-testid="stSidebar"] [data-baseweb="tag"] {{ background:#dbeafe !important; }}
    [data-testid="stSidebar"] [data-baseweb="tag"] span {{ color:#15324b !important; }}
    [data-testid="stSidebar"] [data-baseweb="select"] > div {{ background:#203a52; border-color:#3b556c; }}
    .topbar {{ display:flex; align-items:center; justify-content:space-between; margin-bottom:1.2rem; }}
    .brand {{ display:flex; align-items:center; gap:.85rem; }}
    .brandmark {{ width:44px; height:44px; border-radius:12px; background:{NAVY}; color:white; display:grid; place-items:center; font-size:24px; }}
    .brand h1 {{ margin:0; padding:0; color:{INK}; font-size:1.6rem; font-weight:700; letter-spacing:-.02em; }}
    .brand p {{ margin:.15rem 0 0; color:{MUTED}; font-size:.9rem; }}
    .periodpill {{ background:white; border:1px solid #d5dce5; border-radius:999px; padding:.5rem .9rem; color:{TEXT}; font-size:.85rem; font-weight:500; }}
    .kpi-grid {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; margin:.2rem 0 1.3rem; }}
    .kpi {{ background:white; border:1px solid #dfe5ec; border-radius:14px; padding:16px 18px 14px; box-shadow:0 4px 16px rgba(20,38,64,.05); }}
    .kpi-label {{ color:{MUTED}; font-size:.78rem; font-weight:600; text-transform:uppercase; letter-spacing:.05em; }}
    .kpi-value {{ color:{INK}; font-size:2rem; font-weight:700; line-height:1.15; margin-top:.4rem; }}
    .kpi-meta {{ color:{MUTED}; font-size:.8rem; margin-top:.3rem; }}
    .insight {{ background:#e6f4f4; border-left:4px solid {TEAL}; border-radius:8px; padding:.8rem 1rem; color:#1f3b45; margin:.2rem 0 1.3rem; font-size:.95rem; line-height:1.5; }}
    .note {{ color:{MUTED}; font-size:.82rem; margin:-.4rem 0 1rem; }}
    [data-testid="stPlotlyChart"] {{ background:white; border:1px solid #dfe5ec; border-radius:14px; padding:6px 8px 2px; box-shadow:0 4px 16px rgba(20,38,64,.04); }}
    [data-testid="stTabs"] [role="tablist"] {{ gap:.5rem; border-bottom:1px solid #dfe5ec; margin-bottom:.6rem; }}
    [data-testid="stTabs"] [role="tab"] {{ background:white; border:1px solid #dfe5ec; border-bottom:none; border-radius:10px 10px 0 0; padding:.55rem 1.15rem; cursor:pointer; }}
    [data-testid="stTabs"] [role="tab"] p {{ font-size:.95rem; font-weight:600; color:{TEXT}; }}
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ background:{NAVY}; border-color:{NAVY}; }}
    [data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color:white; }}
    [data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [data-baseweb="tab-border"], [data-testid="stTabs"] .react-aria-SelectionIndicator {{ display:none; }}
    .source {{ color:{MUTED}; font-size:.78rem; margin-top:1.2rem; }}
    @media(max-width:900px) {{ .kpi-grid{{grid-template-columns:repeat(2,minmax(0,1fr));}} .periodpill{{display:none;}} }}
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Données (couche GOLD uniquement)
# ---------------------------------------------------------------------------
admissions = query("""
    SELECT d.nk_date, s.nom_service, f.nb_admissions, f.duree_sejour_jours, f.statut_sejour,
           COALESCE(m.groupe_pathologique, 'Non renseigné') AS groupe_pathologique,
           COALESCE(m.motif, 'Non renseigné') AS motif
    FROM fait_admission f
    JOIN dim_date d ON d.sk_date = f.sk_date_admission
    JOIN dim_service s ON s.sk_service = f.sk_service
    JOIN dim_motif m ON m.sk_motif = f.sk_motif
""")
prescriptions = query("""
    SELECT d.nk_date, s.nom_service, t.type_prescription, t.libelle_prescription, f.nb_prescriptions
    FROM fait_prescription f
    JOIN dim_date d ON d.sk_date = f.sk_date_prescription
    JOIN dim_service s ON s.sk_service = f.sk_service
    JOIN dim_type_prescription t ON t.sk_type_prescription = f.sk_type_prescription
""")
occupation = query("""
    SELECT d.nk_date, s.nom_service, f.lits_installes, f.lits_occupes, f.sur_occupation
    FROM fait_occupation_lits f
    JOIN dim_date d ON d.sk_date = f.sk_date
    JOIN dim_service s ON s.sk_service = f.sk_service
""")
for frame in (admissions, prescriptions, occupation):
    frame["date"] = pd.to_datetime(frame["nk_date"])
    frame["month"] = frame["date"].dt.to_period("M").dt.to_timestamp()

all_services = sorted(set(admissions.nom_service) | set(prescriptions.nom_service) | set(occupation.nom_service))
all_months = pd.DatetimeIndex(sorted(set(admissions.month) | set(prescriptions.month) | set(occupation.month)))
# Les admissions et l'occupation s'arrêtent au 31/10/2026 ; novembre 2026 ne contient que 4 jours de prescriptions.
LAST_FULL_MONTH = min(admissions.month.max(), occupation.month.max())
months_options = all_months[all_months <= LAST_FULL_MONTH]

with st.sidebar:
    st.markdown("### Observatoire GOLD")
    st.caption("Filtres — ils s'appliquent aux trois faits : admissions, prescriptions et occupation des lits.")
    period = st.select_slider("Période", options=list(months_options),
                              value=(months_options.min(), months_options.max()),
                              format_func=lambda d: mois_label(d))
    services = st.multiselect("Services", all_services, default=all_services)
    st.divider()
    st.caption("Novembre 2026 (4 jours de prescriptions seulement) est exclu pour ne pas créer de fausse chute.")

if not services:
    st.warning("Sélectionnez au moins un service.")
    st.stop()

start, end = pd.Timestamp(period[0]), pd.Timestamp(period[1])
adm = admissions[admissions.month.between(start, end) & admissions.nom_service.isin(services)].copy()
pre = prescriptions[prescriptions.month.between(start, end) & prescriptions.nom_service.isin(services)].copy()
occ = occupation[occupation.month.between(start, end) & occupation.nom_service.isin(services)].copy()

terminated = adm[(adm.statut_sejour == "Terminé") & adm.duree_sejour_jours.notna()]
mean_stay = terminated.duree_sejour_jours.mean() if len(terminated) else float("nan")
occ_rate = 100 * occ.lits_occupes.sum() / occ.lits_installes.sum() if occ.lits_installes.sum() else float("nan")
sur_days = int((occ.sur_occupation == "OUI").sum())
months_span = pd.date_range(start, end, freq="MS")

st.markdown(
    f"""
    <div class="topbar">
      <div class="brand"><div class="brandmark">✚</div><div><h1>Observatoire hospitalier</h1>
      <p>Admissions, prescriptions et occupation des lits · couche GOLD</p></div></div>
      <div class="periodpill">{mois_label(start)} → {mois_label(end)} · {len(services)} service{'s' if len(services) > 1 else ''}</div>
    </div>
    <div class="kpi-grid">
      <div class="kpi"><div class="kpi-label">Admissions</div><div class="kpi-value">{fr_int(adm.nb_admissions.sum())}</div>
        <div class="kpi-meta">séjours admis sur la période</div></div>
      <div class="kpi"><div class="kpi-label">Prescriptions</div><div class="kpi-value">{fr_int(pre.nb_prescriptions.sum())}</div>
        <div class="kpi-meta">médicaments, examens et soins · hors nov. 2026 (mois incomplet)</div></div>
      <div class="kpi"><div class="kpi-label">Taux d'occupation</div><div class="kpi-value">{fr_dec(occ_rate)} %</div>
        <div class="kpi-meta">lits occupés / lits installés · {sur_days} jours-service en surcapacité</div></div>
      <div class="kpi"><div class="kpi-label">Durée moyenne de séjour</div><div class="kpi-value">{fr_dec(mean_stay, 2)} j</div>
        <div class="kpi-meta">sur {fr_int(len(terminated))} séjours terminés</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# Graphiques : axes visibles, titres lisibles, unités explicites
# ---------------------------------------------------------------------------
def style_fig(fig, title, subtitle=None, height=400, x_title=None, y_title=None, legend=True):
    full_title = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{MUTED}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(
        template="plotly_white",
        separators=", ",
        font=dict(family="Inter, Arial, sans-serif", size=13, color=TEXT),
        title=dict(text=full_title, x=0.01, xanchor="left", y=0.97, yanchor="top", font=dict(size=17, color=INK)),
        paper_bgcolor="white", plot_bgcolor="white",
        height=height,
        margin=dict(l=70, r=25, t=85 if subtitle else 65, b=60),
        hoverlabel=dict(bgcolor="white", font_size=13, font_color=INK),
        legend=dict(title_text="", orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1,
                    font=dict(size=12, color=TEXT)),
        showlegend=legend,
    )
    axis_common = dict(showline=True, linecolor=AXIS, linewidth=1, ticks="outside", tickcolor=AXIS, ticklen=5,
                       tickfont=dict(size=12, color=TEXT), title_font=dict(size=13, color=INK))
    fig.update_xaxes(**axis_common, title_text=x_title, showgrid=False)
    fig.update_yaxes(**axis_common, title_text=y_title, showgrid=True, gridcolor=GRID, zeroline=False)
    return fig


def month_axis(fig, months):
    months = pd.DatetimeIndex(months)
    step = 1 if len(months) <= 8 else 3 if len(months) <= 24 else 6
    ticks = [m for m in months if (m.month - 1) % step == 0] or list(months)
    fig.update_xaxes(tickvals=ticks, ticktext=[mois_label(m) for m in ticks],
                     range=[months.min() - pd.Timedelta(days=12), months.max() + pd.Timedelta(days=12)])
    return fig


_chart_counter = iter(range(1000))


def show(fig, where=st):
    where.plotly_chart(fig, theme=None, config=PLOT_CONFIG, key=f"chart_{next(_chart_counter)}")


def monthly(df, value, by=None):
    keys = ["month"] + ([by] if by else [])
    out = df.groupby(keys, as_index=False)[value].sum()
    if by is None:   # pas de mois vides inventés, mais pas de mois manquants non plus
        out = out.set_index("month").reindex(months_span, fill_value=0).rename_axis("month").reset_index()
    return out


def occupation_monthly(df, by=None):
    keys = ["month"] + ([by] if by else [])
    out = df.groupby(keys, as_index=False).agg(lits_occupes=("lits_occupes", "sum"), lits_installes=("lits_installes", "sum"))
    out["taux"] = 100 * out.lits_occupes / out.lits_installes      # taux pondéré, jamais une moyenne de taux
    return out


def seasonal_text(series, value, unit, fmt):
    """Interprétation : moyenne des mois d'hiver (déc.-févr.) contre mois d'été (juin-août)."""
    s = series.copy()
    s["m"] = s.month.dt.month
    winter = s[s.m.isin([12, 1, 2])]
    summer = s[s.m.isin([6, 7, 8])]
    if winter.empty or summer.empty:
        return None
    return fmt(winter[value].mean()), fmt(summer[value].mean())


def fig_admissions_trend(height=400):
    trend = monthly(adm, "nb_admissions")
    fig = go.Figure(go.Scatter(x=trend.month, y=trend.nb_admissions, mode="lines+markers",
                               line=dict(color=TEAL, width=2.5), marker=dict(size=6),
                               fill="tozeroy", fillcolor="rgba(15,124,134,.10)",
                               hovertemplate="%{x|%m/%Y} : %{y} admissions<extra></extra>"))
    style_fig(fig, "Admissions par mois", "Nombre d'admissions, tous services sélectionnés", height,
              y_title="Admissions (nombre)", legend=False)
    fig.update_yaxes(rangemode="tozero")
    return month_axis(fig, months_span), trend


def fig_occupation_trend(height=400):
    tot = occupation_monthly(occ)
    fig = go.Figure(go.Scatter(x=tot.month, y=tot.taux, mode="lines+markers", line=dict(color=NAVY, width=2.5),
                               marker=dict(size=6), hovertemplate="%{x|%m/%Y} : %{y:.1f} %<extra></extra>"))
    style_fig(fig, "Taux d'occupation des lits par mois",
              "Somme des lits occupés / somme des lits installés (taux pondéré)", height,
              y_title="Taux d'occupation (%)", legend=False)
    fig.update_yaxes(rangemode="tozero", ticksuffix=" %")
    return month_axis(fig, months_span), tot


def fig_prescriptions_by_type(height=400):
    by_type = pre.groupby(["month", "type_prescription"], as_index=False).nb_prescriptions.sum()
    fig = px.bar(by_type, x="month", y="nb_prescriptions", color="type_prescription",
                 color_discrete_map=TYPE_COLORS, category_orders={"type_prescription": list(TYPE_COLORS)})
    fig.update_traces(hovertemplate="%{x|%m/%Y} : %{y} prescriptions<extra>%{fullData.name}</extra>", marker_line_width=0)
    style_fig(fig, "Prescriptions par mois et par type", "Barres empilées : médicaments, examens et soins", height,
              y_title="Prescriptions (nombre)")
    fig.update_layout(barmode="stack", bargap=.2)
    fig.update_yaxes(rangemode="tozero")
    return month_axis(fig, months_span)


def fig_surcapacite(height=400):
    sur = (occ.assign(oui=occ.sur_occupation.eq("OUI")).groupby("nom_service", as_index=False).oui.sum()
           .rename(columns={"oui": "jours"}).sort_values("jours"))
    fig = go.Figure(go.Bar(x=sur.jours, y=sur.nom_service, orientation="h", marker_color=TEAL,
                           text=sur.jours, textposition="outside", textfont=dict(color=INK, size=12),
                           hovertemplate="%{y} : %{x} jours<extra></extra>"))
    style_fig(fig, "Jours en surcapacité par service", "Jours où les lits occupés dépassent les lits installés",
              height, x_title="Jours en surcapacité (nombre)", legend=False)
    fig.update_xaxes(rangemode="tozero", showgrid=True, gridcolor=GRID, range=[0, max(sur.jours.max(), 1) * 1.15])
    fig.update_yaxes(showgrid=False)
    fig.update_layout(margin=dict(l=170))
    return fig


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------
tab_overview, tab_adm, tab_pre, tab_occ = st.tabs(
    ["Vue d'ensemble", "Admissions", "Prescriptions", "Occupation des lits"])

with tab_overview:
    fig, trend = fig_admissions_trend(420)
    show(fig)

    adm_season = seasonal_text(trend, "nb_admissions", "admissions", lambda v: fr_int(v))
    occ_fig, occ_tot = fig_occupation_trend(400)
    occ_season = seasonal_text(occ_tot, "taux", "%", lambda v: fr_dec(v) + " %")
    if adm_season and occ_season and len(trend) >= 12:
        peak, low = trend.loc[trend.nb_admissions.idxmax()], trend.loc[trend.nb_admissions.idxmin()]
        st.markdown(
            f"""<div class="insight"><b>Interprétation.</b> L'activité est nettement <b>saisonnière</b> : chaque année,
            les admissions sont plus élevées en hiver ({adm_season[0]} par mois en moyenne de décembre à février) qu'en été
            ({adm_season[1]} de juin à août), avec un maximum de {fr_int(peak.nb_admissions)} en {mois_label(peak.month, False)}
            et un minimum de {fr_int(low.nb_admissions)} en {mois_label(low.month, False)}. Le taux d'occupation suit le même
            cycle ({occ_season[0]} en hiver contre {occ_season[1]} en été) ; avec trois années d'historique, on ne peut pas
            affirmer de tendance de fond au-delà de ce cycle.</div>""",
            unsafe_allow_html=True,
        )
    else:
        st.markdown('<div class="note">Sélectionnez au moins 12 mois pour lire la saisonnalité.</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2, gap="medium")
    show(occ_fig, c1)
    show(fig_surcapacite(400), c2)
    show(fig_prescriptions_by_type(400))

with tab_adm:
    fig, _ = fig_admissions_trend(400)
    show(fig)
    c1, c2 = st.columns(2, gap="medium")

    duration = (terminated.groupby("nom_service").duree_sejour_jours.agg(["mean", "count"]).reset_index()
                .sort_values("mean"))
    fig = go.Figure(go.Bar(x=duration["mean"], y=duration.nom_service, orientation="h", marker_color=NAVY,
                           text=[f"{fr_dec(m)} j (n={c})" for m, c in zip(duration["mean"], duration["count"])],
                           textposition="outside", textfont=dict(color=INK, size=12),
                           hovertemplate="%{y} : %{x:.2f} jours<extra></extra>"))
    style_fig(fig, "Durée moyenne de séjour par service", "Séjours terminés uniquement ; n = nombre de séjours",
              440, x_title="Durée moyenne (jours)", legend=False)
    fig.update_xaxes(rangemode="tozero", showgrid=True, gridcolor=GRID, range=[0, duration["mean"].max() * 1.35])
    fig.update_yaxes(showgrid=False)
    fig.update_layout(margin=dict(l=170))
    show(fig, c1)

    motifs = adm.groupby("motif", as_index=False).nb_admissions.sum().nlargest(10, "nb_admissions").sort_values("nb_admissions")
    fig = go.Figure(go.Bar(x=motifs.nb_admissions, y=motifs.motif, orientation="h", marker_color=TEAL,
                           text=motifs.nb_admissions, textposition="outside", textfont=dict(color=INK, size=12),
                           hovertemplate="%{y} : %{x} admissions<extra></extra>"))
    style_fig(fig, "Les 10 motifs d'admission les plus fréquents", "Les admissions au motif « Non renseigné » restent comptées dans les totaux",
              440, x_title="Admissions (nombre)", legend=False)
    fig.update_xaxes(rangemode="tozero", showgrid=True, gridcolor=GRID, range=[0, motifs.nb_admissions.max() * 1.15])
    fig.update_yaxes(showgrid=False, automargin=True)
    show(fig, c2)

with tab_pre:
    show(fig_prescriptions_by_type(420))
    service_choice = st.selectbox("Service pour le classement des libellés", services, key="sel_libelles")
    top = (pre[pre.nom_service == service_choice].groupby("libelle_prescription", as_index=False).nb_prescriptions.sum()
           .nlargest(5, "nb_prescriptions").sort_values("nb_prescriptions"))
    fig = go.Figure(go.Bar(x=top.nb_prescriptions, y=top.libelle_prescription, orientation="h", marker_color=CORAL,
                           text=top.nb_prescriptions, textposition="outside", textfont=dict(color=INK, size=12),
                           hovertemplate="%{y} : %{x} prescriptions<extra></extra>"))
    style_fig(fig, f"Les 5 libellés les plus prescrits — {service_choice}", None, 360,
              x_title="Prescriptions (nombre)", legend=False)
    fig.update_xaxes(rangemode="tozero", showgrid=True, gridcolor=GRID,
                     range=[0, (top.nb_prescriptions.max() if len(top) else 1) * 1.15])
    fig.update_yaxes(showgrid=False, automargin=True)
    show(fig)

with tab_occ:
    fig, _ = fig_occupation_trend(400)
    show(fig)

    by_service = occupation_monthly(occ, "nom_service")
    heat = by_service.pivot(index="nom_service", columns="month", values="taux").reindex(columns=months_span)
    fig = go.Figure(go.Heatmap(z=heat.values, x=heat.columns, y=heat.index, colorscale="Blues", zmin=0,
                               colorbar=dict(title=dict(text="Taux (%)", font=dict(color=INK)), ticksuffix=" %",
                                             tickfont=dict(color=TEXT)),
                               hovertemplate="%{y} · %{x|%m/%Y} : %{z:.1f} %<extra></extra>", xgap=1, ygap=1))
    style_fig(fig, "Taux d'occupation par service et par mois", "Plus la case est foncée, plus le service est occupé",
              420, legend=False)
    fig.update_xaxes(showline=False)
    fig.update_yaxes(showgrid=False, showline=False, automargin=True)
    show(month_axis(fig, months_span))

    c1, c2 = st.columns([1, 1.6], gap="medium")
    show(fig_surcapacite(420), c1)
    daily_service = c2.selectbox("Service pour la courbe journalière", services, key="sel_journalier")
    daily = occupation[(occupation.nom_service == daily_service) & occupation.month.between(start, end)].copy()
    daily["taux"] = 100 * daily.lits_occupes / daily.lits_installes
    days = pd.date_range(start, end + pd.offsets.MonthEnd(0), freq="D")
    daily = daily.set_index("date").reindex(days).rename_axis("date").reset_index()   # jours absents = trous
    fig = go.Figure(go.Scatter(x=daily.date, y=daily.taux, mode="lines", line=dict(color=TEAL, width=1.5),
                               connectgaps=False, hovertemplate="%{x|%d/%m/%Y} : %{y:.1f} %<extra></extra>"))
    fig.add_hline(y=100, line_dash="dot", line_color=CORAL, annotation_text="100 % (capacité)",
                  annotation_font_color=CORAL)
    style_fig(fig, f"Taux d'occupation journalier — {daily_service}", "Les jours non observés restent des trous",
              360, y_title="Taux d'occupation (%)", legend=False)
    fig.update_yaxes(rangemode="tozero", ticksuffix=" %")
    show(month_axis(fig, months_span), c2)

st.markdown('<div class="source">Source : gold.db (couche GOLD, lecture seule) · aucune donnée nominative · '
            'taux recalculés comme somme des lits occupés / somme des lits installés.</div>', unsafe_allow_html=True)
