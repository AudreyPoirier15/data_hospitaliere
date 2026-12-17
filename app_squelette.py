"""
Observatoire hospitalier - application Streamlit sur la base GOLD.
"""
import os
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


HERE = Path(__file__).parent
DB_PATH = Path(os.environ.get("GOLD_DB", HERE / "gold.db"))


@st.cache_resource
def connection():
    uri = "file:" + DB_PATH.resolve().as_posix() + "?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


@st.cache_data(ttl=3600)
def query(sql, params=None):
    return pd.read_sql_query(sql, connection(), params=params or {})


st.set_page_config(
    page_title="Observatoire hospitalier",
    page_icon="✚",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700&display=swap');
    :root { --ink:#172033; --muted:#68738a; --navy:#16324f; --teal:#1594a0; --coral:#ef765c; --paper:#f4f6f8; }
    html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
    .stApp { background:var(--paper); }
    #MainMenu, footer { visibility:hidden; }
    header[data-testid="stHeader"] { background:rgba(244,246,248,.92); }
    [data-testid="stSidebar"] { background:#13283d; border-right:0; width:300px!important; min-width:300px!important; }
    [data-testid="stSidebarContent"] { width:300px!important; }
    [data-testid="stSidebar"] * { color:#f8fafc; }
    [data-testid="stSidebar"] [data-testid="stSlider"] { padding-top:.2rem; }
    [data-testid="stSidebar"] .stMultiSelect div[data-baseweb="select"] > div { background:#203a52; border-color:#39536a; }
    [data-testid="stSidebar"] [data-baseweb="tag"] { background:#dbeafe; }
    [data-testid="stSidebar"] [data-baseweb="tag"] * { color:#15324b !important; }
    .block-container { max-width:1450px; padding:1.15rem 1.55rem 3.5rem; }
    [data-testid="stTabs"] [role="tablist"] { gap:.4rem; }
    [data-testid="stTabs"] [role="tab"] { border-radius:999px; padding:.55rem 1.1rem; background:#fff; border:1px solid #e5e9ef; }
    [data-testid="stTabs"] [aria-selected="true"] { background:var(--navy)!important; color:white!important; border-color:var(--navy)!important; }
    [data-testid="stTabs"] [aria-selected="true"] p { color:white!important; }
    .topbar { display:flex; align-items:center; justify-content:space-between; margin-bottom:1.35rem; }
    .brand { display:flex; align-items:center; gap:.85rem; }
    .brandmark { width:44px; height:44px; border-radius:13px; background:#16324f; color:white; display:grid; place-items:center; font-size:25px; }
    .brand h1 { font-family:'Manrope',sans-serif; margin:0; color:var(--ink); font-size:1.55rem; letter-spacing:-.035em; }
    .brand p { margin:.12rem 0 0; color:var(--muted); font-size:.86rem; }
    .periodpill { background:white; border:1px solid #dde3ea; border-radius:999px; padding:.55rem .85rem; color:#556175; font-size:.82rem; }
    .kpi-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:14px; margin:.2rem 0 1.4rem; }
    .kpi { background:white; border:1px solid #e4e8ee; border-radius:16px; padding:17px 18px 15px; min-height:112px; box-shadow:0 8px 28px rgba(20,38,64,.055); }
    .kpi-label { color:#748096; font-size:.78rem; font-weight:700; text-transform:uppercase; letter-spacing:.055em; }
    .kpi-value { color:var(--ink); font-family:'Manrope',sans-serif; font-size:2rem; line-height:1.12; margin-top:.55rem; letter-spacing:-.035em; }
    .kpi-meta { color:#8a94a6; font-size:.76rem; margin-top:.35rem; }
    .section-title { font-family:'Manrope',sans-serif; color:var(--ink); font-size:1.18rem; margin:.25rem 0 .85rem; }
    .panel { background:white; border:1px solid #e5e9ef; border-radius:16px; padding:16px 18px 8px; box-shadow:0 8px 28px rgba(20,38,64,.045); }
    .insight { background:#eaf7f7; border-left:4px solid var(--teal); border-radius:10px; padding:.85rem 1rem; color:#38515c; margin:.8rem 0 1.2rem; }
    .source { color:#8b94a5; font-size:.72rem; margin-top:1.2rem; }
    .sidebar-title { font-family:'Manrope',sans-serif!important; font-size:1.1rem!important; margin:.2rem 0 1.3rem!important; }
    @media(max-width:900px) { .kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr));} .periodpill{display:none;} }
    </style>
    """,
    unsafe_allow_html=True,
)


admissions = query("""
    SELECT d.nk_date, d.annee, d.mois, d.libelle_mois, s.nom_service,
           f.nb_admissions, f.duree_sejour_jours, f.statut_sejour,
           COALESCE(m.groupe_pathologique, 'Non renseigné') AS groupe_pathologique,
           COALESCE(m.motif, 'Non renseigné') AS motif
    FROM fait_admission f
    JOIN dim_date d ON d.sk_date=f.sk_date_admission
    JOIN dim_service s ON s.sk_service=f.sk_service
    JOIN dim_motif m ON m.sk_motif=f.sk_motif
""")
prescriptions = query("""
    SELECT d.nk_date, d.annee, d.mois, d.libelle_mois, s.nom_service,
           t.type_prescription, f.nb_prescriptions, f.hors_sejour,
           t.libelle_prescription
    FROM fait_prescription f
    LEFT JOIN dim_date d ON d.sk_date=f.sk_date_prescription
    LEFT JOIN dim_service s ON s.sk_service=f.sk_service
    LEFT JOIN dim_type_prescription t ON t.sk_type_prescription=f.sk_type_prescription
""")
occupation = query("""
    SELECT d.nk_date, d.annee, d.mois, d.libelle_mois, s.nom_service,
           f.lits_installes, f.lits_occupes, f.sur_occupation
    FROM fait_occupation_lits f
    JOIN dim_date d ON d.sk_date=f.sk_date
    JOIN dim_service s ON s.sk_service=f.sk_service
""")

for frame in (admissions, prescriptions, occupation):
    frame["date"] = pd.to_datetime(frame["nk_date"])
    frame["month"] = frame["date"].dt.to_period("M").dt.to_timestamp()

all_services = sorted(set(admissions.nom_service) | set(prescriptions.nom_service) | set(occupation.nom_service))
all_months = pd.DatetimeIndex(sorted(set(admissions.month) | set(prescriptions.month) | set(occupation.month)))
safe_end = pd.Timestamp("2026-10-01") if pd.Timestamp("2026-10-01") in all_months else all_months.max()

with st.sidebar:
    st.markdown('<p class="sidebar-title">Observatoire GOLD</p>', unsafe_allow_html=True)
    st.caption("ACTIVITÉ HOSPITALIÈRE")
    period = st.select_slider(
        "Période",
        options=all_months,
        value=(all_months.min(), safe_end),
        format_func=lambda d: pd.Timestamp(d).strftime("%m/%Y"),
    )
    services = st.multiselect("Services", all_services, default=all_services)
    section = st.radio(
        "Navigation",
        ["Vue exécutive", "Admissions", "Prescriptions", "Occupation"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("Filtres appliqués aux trois faits.\nLes taux sont recalculés par agrégation.")

if not services:
    st.warning("Sélectionnez au moins un service.")
    st.stop()

start, end = pd.Timestamp(period[0]), pd.Timestamp(period[1])
adm = admissions[admissions["month"].between(start, end) & admissions.nom_service.isin(services)].copy()
pre = prescriptions[prescriptions["month"].between(start, end) & prescriptions.nom_service.isin(services)].copy()
occ = occupation[occupation["month"].between(start, end) & occupation.nom_service.isin(services)].copy()

admissions_n = int(adm.nb_admissions.sum())
prescriptions_n = int(pre.nb_prescriptions.sum())
occupation_pct = (occ.lits_occupes.sum() / occ.lits_installes.sum() * 100) if occ.lits_installes.sum() else 0
terminated = adm[(adm.statut_sejour == "Terminé") & adm.duree_sejour_jours.notna()]
mean_stay = terminated.duree_sejour_jours.mean() if len(terminated) else 0

admissions_label = f"{admissions_n:,}".replace(",", " ")
prescriptions_label = f"{prescriptions_n:,}".replace(",", " ")
terminated_label = f"{len(terminated):,}".replace(",", " ")
st.markdown(
    f"""
    <div class="topbar">
      <div class="brand"><div class="brandmark">✚</div><div><h1>Observatoire hospitalier</h1><p>Activité, prescriptions et capacité · données GOLD</p></div></div>
      <div class="periodpill">{pd.Timestamp(start).strftime('%m/%Y')} — {pd.Timestamp(end).strftime('%m/%Y')} · {len(services)} services</div>
    </div>
    <div class="kpi-grid">
      <div class="kpi"><div class="kpi-label">Admissions</div><div class="kpi-value">{admissions_label}</div><div class="kpi-meta">séjours enregistrés</div></div>
      <div class="kpi"><div class="kpi-label">Prescriptions</div><div class="kpi-value">{prescriptions_label}</div><div class="kpi-meta">actes prescrits</div></div>
      <div class="kpi"><div class="kpi-label">Occupation</div><div class="kpi-value">{occupation_pct:.1f}%</div><div class="kpi-meta">lits occupés / installés</div></div>
      <div class="kpi"><div class="kpi-label">Durée moyenne</div><div class="kpi-value">{mean_stay:.2f} j</div><div class="kpi-meta">{terminated_label} séjours terminés</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)

PLOT_TEMPLATE = "plotly_white"
CHART_LAYOUT = dict(
    template=PLOT_TEMPLATE,
    font=dict(family="DM Sans", color="#3d475b"),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=30, r=20, t=55, b=35),
)


def style_fig(fig, title, height=390):
    fig.update_layout(**CHART_LAYOUT, title=dict(text=title, x=.02, xanchor="left", font=dict(size=17, color="#172033")), height=height)
    fig.update_yaxes(showgrid=True, gridcolor="#edf0f4", zeroline=False)
    fig.update_xaxes(showgrid=False)
    return fig


if section == "Vue exécutive":
    left, right = st.columns([1.55, 1], gap="medium")
    trend = adm.groupby("month", as_index=False).nb_admissions.sum()
    fig = px.area(trend, x="month", y="nb_admissions", markers=True)
    fig.update_traces(line_color="#1594a0", fillcolor="rgba(21,148,160,.16)")
    style_fig(fig, "Admissions mensuelles", 400)
    fig.update_layout(yaxis_title="Admissions", xaxis_title="")
    left.plotly_chart(fig, use_container_width=True)

    type_data = pre.groupby("type_prescription", as_index=False).nb_prescriptions.sum()
    fig = px.pie(type_data, names="type_prescription", values="nb_prescriptions", hole=.68,
                 color_discrete_sequence=["#ef765c", "#1594a0", "#f2b84b"])
    fig.update_layout(**CHART_LAYOUT, title=dict(text="Prescriptions", x=.02, font=dict(size=17)), height=390, showlegend=True)
    fig.update_traces(textposition="outside")
    right.plotly_chart(fig, use_container_width=True)

    peak = trend.loc[trend.nb_admissions.idxmax()] if not trend.empty else None
    low = trend.loc[trend.nb_admissions.idxmin()] if not trend.empty else None
    if peak is not None and low is not None:
        st.markdown(
            f'<div class="insight"><b>Lecture rapide.</b> Pic mensuel : {int(peak.nb_admissions):,} admissions en '
            f'{pd.Timestamp(peak.month).strftime("%m/%Y")} ; minimum : {int(low.nb_admissions):,} en '
            f'{pd.Timestamp(low.month).strftime("%m/%Y")}.</div>',
            unsafe_allow_html=True,
        )

    c1, c2 = st.columns(2, gap="large")
    occ_month = occ.groupby(["month", "nom_service"], as_index=False).agg(lits_occupes=("lits_occupes","sum"), lits_installes=("lits_installes","sum"))
    occ_month["taux"] = 100 * occ_month.lits_occupes / occ_month.lits_installes
    fig = px.line(occ_month, x="month", y="taux", color="nom_service", markers=True)
    style_fig(fig, "Taux d'occupation mensuel", 380)
    fig.update_layout(yaxis_title="Taux (%)", xaxis_title="", legend=dict(orientation="h", y=-.28))
    c1.plotly_chart(fig, use_container_width=True)

    sur = occ.groupby("nom_service", as_index=False).sur_occupation.apply(lambda s: (s=="OUI").sum()).rename(columns={"sur_occupation":"jours"})
    sur = sur.sort_values("jours")
    fig = px.bar(sur, x="jours", y="nom_service", orientation="h", text="jours",
                 color="jours", color_continuous_scale=["#dbe9ee","#1594a0"])
    style_fig(fig, "Jours en surcapacité", 380)
    fig.update_layout(xaxis_title="Jours", yaxis_title="", coloraxis_showscale=False)
    c2.plotly_chart(fig, use_container_width=True)

elif section == "Admissions":
    adm_series = adm.groupby(["month","nom_service"], as_index=False).nb_admissions.sum()
    fig = px.line(adm_series, x="month", y="nb_admissions", color="nom_service", markers=True)
    style_fig(fig, "Admissions mensuelles par service", 430)
    fig.update_layout(yaxis_title="Admissions", xaxis_title="", legend=dict(orientation="h", y=-.28))
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns([1.05, 1], gap="large")
    duration = terminated.groupby("nom_service").duree_sejour_jours.agg(["mean","count"]).reset_index().sort_values("mean")
    fig = px.bar(duration, x="mean", y="nom_service", orientation="h", text=duration["mean"].round(1), color="count",
                 color_continuous_scale=["#dfeaf0","#16324f"])
    style_fig(fig, "Durée moyenne des séjours terminés", 430)
    fig.update_layout(xaxis_title="Jours", yaxis_title="", coloraxis_showscale=False)
    c1.plotly_chart(fig, use_container_width=True)

    motifs = adm.groupby(["groupe_pathologique","motif"], as_index=False).nb_admissions.sum().nlargest(15,"nb_admissions")
    fig = px.treemap(motifs, path=["groupe_pathologique","motif"], values="nb_admissions",
                     color="nb_admissions", color_continuous_scale=["#dff1f2","#1594a0"])
    fig.update_layout(**CHART_LAYOUT, title=dict(text="Motifs les plus fréquents", x=.02, font=dict(size=17)), height=430)
    c2.plotly_chart(fig, use_container_width=True)

elif section == "Prescriptions":
    by_type = pre.groupby(["month","type_prescription"], as_index=False).nb_prescriptions.sum()
    fig = px.bar(by_type, x="month", y="nb_prescriptions", color="type_prescription", barmode="stack",
                 color_discrete_sequence=["#ef765c","#1594a0","#f2b84b"])
    style_fig(fig, "Prescriptions mensuelles par type", 430)
    fig.update_layout(yaxis_title="Prescriptions", xaxis_title="", legend=dict(orientation="h", y=-.28))
    st.plotly_chart(fig, use_container_width=True)

    top = (pre.groupby(["nom_service","libelle_prescription"], as_index=False).nb_prescriptions.sum()
           .sort_values(["nom_service","nb_prescriptions"], ascending=[True,False]).groupby("nom_service").head(5))
    top["service_label"] = top.nom_service + " · " + top.libelle_prescription
    fig = px.bar(top.sort_values("nb_prescriptions"), x="nb_prescriptions", y="service_label", orientation="h",
                 color="nom_service")
    style_fig(fig, "Top 5 des libellés prescrits par service", 520)
    fig.update_layout(xaxis_title="Prescriptions", yaxis_title="", showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

else:
    occ_month = occ.groupby(["month","nom_service"], as_index=False).agg(lits_occupes=("lits_occupes","sum"), lits_installes=("lits_installes","sum"))
    occ_month["taux"] = 100 * occ_month.lits_occupes / occ_month.lits_installes
    fig = px.line(occ_month, x="month", y="taux", color="nom_service", markers=True)
    style_fig(fig, "Taux d'occupation mensuel", 430)
    fig.update_layout(yaxis_title="Taux (%)", xaxis_title="", legend=dict(orientation="h", y=-.28))
    st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns([1, 2], gap="large")
    sur = occ.groupby("nom_service", as_index=False).sur_occupation.apply(lambda s: (s=="OUI").sum()).rename(columns={"sur_occupation":"jours"}).sort_values("jours")
    fig = px.bar(sur, x="jours", y="nom_service", orientation="h", text="jours")
    style_fig(fig, "Jours en surcapacité", 400)
    fig.update_layout(xaxis_title="Jours", yaxis_title="")
    c1.plotly_chart(fig, use_container_width=True)

    daily_service = c2.selectbox("Service", services)
    daily = occupation[(occupation.nom_service == daily_service) & occupation["month"].between(start,end)].copy()
    daily["taux"] = 100 * daily.lits_occupes / daily.lits_installes
    fig = px.line(daily, x="nk_date", y="taux", markers=True)
    style_fig(fig, f"Courbe journalière — {daily_service}", 400)
    fig.update_traces(connectgaps=False, line_color="#1594a0")
    fig.update_layout(yaxis_title="Taux (%)", xaxis_title="")
    c2.plotly_chart(fig, use_container_width=True)
    c2.caption("Les jours absents restent des trous : aucune interpolation.")

st.markdown('<div class="source">Source : gold.db · lecture seule · aucune donnée nominative · taux pondérés recalculés</div>', unsafe_allow_html=True)
