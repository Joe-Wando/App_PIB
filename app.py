"""
Petite application Streamlit : PIB et croissance 2000-2025.

Lancement en local :
    streamlit run app.py

L'app lit uniquement les CSV du dossier data/ (créés par telecharger_donnees.py).
Elle n'appelle jamais l'API de la Banque mondiale.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# --- Configuration ------------------------------------------------------------

DOSSIER_DATA = Path(__file__).resolve().parent / "data"

# Nom affiché -> (fichier CSV, unité, nombre de décimales)
INDICATEURS = {
    "PIB par habitant (USD constants 2015)": ("pib_par_habitant.csv", "USD", 0),
    "Croissance du PIB (% par an)": ("croissance.csv", "points de %", 1),
}

ANNEE_FIN_ENTRAINEMENT_BACKTEST = 2018  # backtesting : on apprend jusqu'en 2018

# Réglages des graphiques pour qu'ils restent lisibles sur téléphone
CONFIG_PLOTLY = {"displayModeBar": False, "responsive": True}


def mise_en_page(fig, titre_y):
    """Mise en page commune : compacte, légende sous le graphique."""
    fig.update_layout(
        height=400,
        margin=dict(l=10, r=10, t=30, b=10),
        legend=dict(orientation="h", yanchor="top", y=-0.15, x=0),
        yaxis_title=titre_y,
        hovermode="x unified",
    )
    return fig


@st.cache_data
def charger(nom_fichier):
    """Lit un CSV (mis en cache pour ne pas le relire à chaque clic)."""
    return pd.read_csv(DOSSIER_DATA / nom_fichier)


def regression_lineaire(annees, valeurs):
    """Ajuste une droite valeur = a * annee + b.

    Renvoie (a, b, ecart_type_des_residus).
    """
    a, b = np.polyfit(annees, valeurs, deg=1)
    residus = valeurs - (a * annees + b)
    # ddof=2 : on a estimé 2 paramètres (a et b)
    ecart_type = float(np.std(residus, ddof=2)) if len(annees) > 2 else 0.0
    return a, b, ecart_type


def formater(valeur, unite, decimales):
    """Affiche un nombre à la française : espace pour les milliers, virgule décimale."""
    texte = f"{valeur:,.{decimales}f}".replace(",", " ").replace(".", ",")
    return f"{texte} {unite}"


# --- Page ---------------------------------------------------------------------

st.set_page_config(page_title="PIB 2000-2025", page_icon="📈", layout="centered")

st.title("📈 PIB 2000-2025 : testez un modèle simple")

st.warning(
    "⚠️ **Démo pédagogique, pas une prévision officielle.** "
    "Le modèle ne connaît ni le prix du pétrole ni les crises."
)

# Vérification : les données ont-elles été téléchargées ?
if not (DOSSIER_DATA / "croissance.csv").exists():
    st.error(
        "Données introuvables. Lancez d'abord `python telecharger_donnees.py`."
    )
    st.stop()

# --- 1. Choix du pays et de l'indicateur ---

nom_indicateur = st.selectbox("Indicateur", list(INDICATEURS))
fichier, unite, decimales = INDICATEURS[nom_indicateur]
donnees = charger(fichier)

liste_pays = sorted(donnees["pays"].unique())
pays_defaut = liste_pays.index("Sénégal") if "Sénégal" in liste_pays else 0
pays = st.selectbox("Pays", liste_pays, index=pays_defaut)

serie = donnees[donnees["pays"] == pays].sort_values("annee")
annee_min, annee_max = int(serie["annee"].min()), int(serie["annee"].max())

# --- 2. Courbe historique ---

st.subheader(f"Historique : {pays}")
fig_hist = go.Figure(
    go.Scatter(
        x=serie["annee"],
        y=serie["valeur"],
        mode="lines+markers",
        name="Réel",
        line=dict(color="#1f77b4", width=2),
    )
)
if "Croissance" in nom_indicateur:
    fig_hist.add_hline(y=0, line_width=1, line_color="black")
st.plotly_chart(
    mise_en_page(fig_hist, unite), width="stretch", config=CONFIG_PLOTLY
)

# --- 3. Modèle de tendance ---

st.subheader("Modèle de tendance (droite)")
st.caption(
    "On trace la droite qui passe au plus près des points choisis, "
    "puis on la prolonge dans le futur."
)

annees_entrainement = st.slider(
    "Années utilisées pour entraîner le modèle",
    min_value=annee_min,
    max_value=annee_max,
    value=(annee_min, annee_max),
)
horizon = st.slider("Horizon de prévision (années)", min_value=1, max_value=5, value=3)

debut, fin = annees_entrainement
entrainement = serie[(serie["annee"] >= debut) & (serie["annee"] <= fin)]

if len(entrainement) < 3:
    st.info("Choisissez au moins 3 années pour entraîner le modèle.")
else:
    x = entrainement["annee"].to_numpy(dtype=float)
    y = entrainement["valeur"].to_numpy(dtype=float)
    a, b, sigma = regression_lineaire(x, y)

    # Prévision pour les années qui suivent la fin de l'entraînement
    annees_futures = np.arange(fin + 1, fin + horizon + 1)
    prevision = a * annees_futures + b
    # Bande d'incertitude : ± 2 écarts-types des résidus (≈ 95 % si erreurs "normales")
    bas, haut = prevision - 2 * sigma, prevision + 2 * sigma

    fig_modele = go.Figure()
    fig_modele.add_trace(
        go.Scatter(
            x=serie["annee"], y=serie["valeur"], mode="lines+markers",
            name="Réel", line=dict(color="#1f77b4"),
        )
    )
    fig_modele.add_trace(
        go.Scatter(
            x=x, y=a * x + b, mode="lines", name="Tendance (entraînement)",
            line=dict(color="#ff7f0e", dash="dot"),
        )
    )
    # Bande : on trace le haut puis le bas en remplissant l'espace entre les deux
    fig_modele.add_trace(
        go.Scatter(
            x=np.concatenate([annees_futures, annees_futures[::-1]]),
            y=np.concatenate([haut, bas[::-1]]),
            fill="toself", fillcolor="rgba(255,127,14,0.2)",
            line=dict(width=0), name="Incertitude (± 2 écarts-types)",
            hoverinfo="skip",
        )
    )
    fig_modele.add_trace(
        go.Scatter(
            x=annees_futures, y=prevision, mode="lines+markers", name="Prévision",
            line=dict(color="#ff7f0e", width=3),
        )
    )
    st.plotly_chart(
        mise_en_page(fig_modele, unite), width="stretch", config=CONFIG_PLOTLY
    )

    pente = formater(a, unite, decimales + 1)
    st.markdown(
        f"Sur {debut}-{fin}, la tendance est de **{pente} par an**. "
        f"Prévision pour {annees_futures[-1]} : "
        f"**{formater(prevision[-1], unite, decimales)}** "
        f"(entre {formater(bas[-1], unite, decimales)} "
        f"et {formater(haut[-1], unite, decimales)})."
    )

# --- 4. Mini backtesting ---

st.subheader("Le modèle aurait-il bien prédit le passé ?")
st.caption(
    f"On fait comme si on était en {ANNEE_FIN_ENTRAINEMENT_BACKTEST} : "
    f"le modèle apprend sur {annee_min}-{ANNEE_FIN_ENTRAINEMENT_BACKTEST}, "
    f"prédit {ANNEE_FIN_ENTRAINEMENT_BACKTEST + 1}-2025, "
    "puis on compare avec ce qui s'est vraiment passé."
)

passe = serie[serie["annee"] <= ANNEE_FIN_ENTRAINEMENT_BACKTEST]
futur = serie[serie["annee"] > ANNEE_FIN_ENTRAINEMENT_BACKTEST]

if len(passe) < 3 or futur.empty:
    st.info("Pas assez de données pour ce test.")
else:
    a_bt, b_bt, _ = regression_lineaire(
        passe["annee"].to_numpy(dtype=float), passe["valeur"].to_numpy(dtype=float)
    )
    prevu = a_bt * futur["annee"].to_numpy(dtype=float) + b_bt
    reel = futur["valeur"].to_numpy(dtype=float)
    mae = float(np.mean(np.abs(reel - prevu)))  # erreur absolue moyenne

    fig_bt = go.Figure()
    fig_bt.add_trace(
        go.Scatter(
            x=serie["annee"], y=serie["valeur"], mode="lines+markers",
            name="Réel", line=dict(color="#1f77b4"),
        )
    )
    fig_bt.add_trace(
        go.Scatter(
            x=futur["annee"], y=prevu, mode="lines+markers",
            name=f"Prévu (appris jusqu'en {ANNEE_FIN_ENTRAINEMENT_BACKTEST})",
            line=dict(color="#d62728", dash="dash"),
        )
    )
    fig_bt.add_vline(
        x=ANNEE_FIN_ENTRAINEMENT_BACKTEST + 0.5, line_dash="dot", line_color="grey"
    )
    st.plotly_chart(
        mise_en_page(fig_bt, unite), width="stretch", config=CONFIG_PLOTLY
    )

    st.metric("MAE (erreur absolue moyenne)", formater(mae, unite, decimales))
    st.markdown(
        f"👉 **En clair :** entre {int(futur['annee'].min())} et "
        f"{int(futur['annee'].max())}, le modèle s'est trompé en moyenne de "
        f"**{formater(mae, unite, decimales)}** par année, à la hausse ou à la baisse. "
        "Plus ce chiffre est petit, plus le modèle a vu juste."
    )

    # Tableau détaillé, replié par défaut pour ne pas encombrer l'écran du téléphone
    with st.expander("Voir le détail année par année"):
        detail = pd.DataFrame(
            {
                "Année": futur["annee"].astype(int).to_numpy(),
                "Réel": reel.round(decimales),
                "Prévu": prevu.round(decimales),
                "Écart": (reel - prevu).round(decimales),
            }
        )
        st.dataframe(detail, hide_index=True, width="stretch")

# --- Source ---

st.divider()
st.caption(
    "Source : [Banque mondiale, World Development Indicators]"
    "(https://data.worldbank.org/) — indicateurs NY.GDP.PCAP.KD et "
    "NY.GDP.MKTP.KD.ZG. Licence [CC BY 4.0]"
    "(https://creativecommons.org/licenses/by/4.0/)."
)
