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
LIEN_DEPOT = "https://github.com/Joe-Wando/App_PIB"

# Nom affiché -> (fichier CSV, unité des valeurs, unité des écarts, décimales)
# Pour la croissance, un écart entre deux pourcentages se dit en « points de % ».
INDICATEURS = {
    "PIB par habitant (USD constants 2015)": ("pib_par_habitant.csv", "USD", "USD", 0),
    "Croissance du PIB (% par an)": ("croissance.csv", "%", "points de %", 1),
}

ANNEE_FIN_ENTRAINEMENT_BACKTEST = 2018  # backtesting : on apprend jusqu'en 2018

# Ordre des pays dans la liste déroulante (le premier est affiché par défaut)
ORDRE_PAYS = [
    "Congo", "Sénégal", "Côte d'Ivoire", "Gabon", "France", "États-Unis", "Chine",
]

# Palette commune à tous les graphiques (adaptée au thème sombre)
COULEUR_REEL = "#E6EDF7"  # valeurs réelles : blanc bleuté, comme le texte
BLEU_VIF = "#4C8DFF"  # tendance et prévision
BLEU_BANDE = "rgba(76, 141, 255, 0.22)"  # bande d'incertitude (bleu clair transparent)
GRILLE = "rgba(230, 237, 247, 0.08)"  # grille très légère
FOND_INFOBULLE = "#18294F"  # même couleur que les encadrés du thème

# Graphiques sans barre d'outils : plus propre, surtout sur téléphone
CONFIG_PLOTLY = {"displayModeBar": False, "responsive": True}


# --- Fonctions utilitaires ----------------------------------------------------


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


def formater(valeur, unite, decimales, signe=False):
    """Nombre au format français : espace pour les milliers, virgule décimale.

    signe=True ajoute un « + » devant les nombres positifs (utile pour les variations).
    """
    motif = f"{{:{'+' if signe else ''},.{decimales}f}}"
    texte = motif.format(valeur).replace(",", " ").replace(".", ",")
    return f"{texte} {unite}"


def infobulle(nom, unite, decimales):
    """Modèle d'infobulle plotly : « Réel : 1 234 USD »."""
    return f"{nom} : %{{y:,.{decimales}f}} {unite}<extra></extra>"


def mise_en_page(fig, unite, zero=False):
    """Style commun à tous les graphiques."""
    fig.update_layout(
        height=380,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor="rgba(0,0,0,0)",  # fond transparent : on voit le thème
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=COULEUR_REEL),
        separators=", ",  # virgule décimale, espace pour les milliers
        hovermode="x unified",
        hoverlabel=dict(bgcolor=FOND_INFOBULLE, font_color=COULEUR_REEL),
        legend=dict(orientation="h", yanchor="top", y=-0.15, x=0, title_text=""),
    )
    fig.update_xaxes(
        title_text="Année", tickformat="d", gridcolor=GRILLE, zeroline=False,
        hoverformat="d",
    )
    fig.update_yaxes(title_text=unite, gridcolor=GRILLE, zeroline=False)
    # Zone Covid : l'année 2020 grisée
    fig.add_vrect(
        x0=2019.5, x1=2020.5, fillcolor="white", opacity=0.07, line_width=0,
        annotation_text="Covid", annotation_position="top left",
        annotation_font=dict(size=11, color="#9AA8C2"),
    )
    # Ligne du zéro, utile pour la croissance (négatif = récession)
    if zero:
        fig.add_hline(y=0, line_width=1, line_color=COULEUR_REEL, opacity=0.4)
    return fig


def courbe_reelle(serie, unite, decimales):
    """Trace des valeurs réelles, identique sur tous les graphiques."""
    return go.Scatter(
        x=serie["annee"], y=serie["valeur"], mode="lines+markers", name="Réel",
        line=dict(color=COULEUR_REEL, width=2), marker=dict(size=5),
        hovertemplate=infobulle("Réel", unite, decimales),
    )


def afficher(fig):
    """Affiche un graphique sur toute la largeur disponible."""
    st.plotly_chart(fig, width="stretch", config=CONFIG_PLOTLY)


# --- Page ---------------------------------------------------------------------

st.set_page_config(page_title="PIB 2000-2025", page_icon="📈", layout="centered")

# Cartes de chiffres un peu plus compactes, pour que 4 tiennent sur une ligne
st.markdown(
    "<style>[data-testid='stMetricValue']{font-size:1.5rem;}</style>",
    unsafe_allow_html=True,
)

# --- 1. En-tête ---

st.title("PIB 2000-2025")
st.markdown(
    "Congo, Sénégal, Côte d'Ivoire, Gabon, France, États-Unis, Chine : "
    "explorez 25 ans de chiffres et voyez jusqu'où une simple droite "
    "peut prévoir l'économie."
)
st.caption(
    "Projection par tendance linéaire, à visée illustrative. "
    "Ne constitue pas une prévision officielle."
)

# Vérification : les données ont-elles été téléchargées ?
if not (DOSSIER_DATA / "croissance.csv").exists():
    st.error("Données introuvables. Lancez d'abord `python telecharger_donnees.py`.")
    st.stop()

# --- 2. Choix de l'indicateur et du pays, côte à côte ---

col_indicateur, col_pays = st.columns(2)
with col_indicateur:
    nom_indicateur = st.selectbox("Indicateur", list(INDICATEURS))
fichier, unite, unite_ecart, decimales = INDICATEURS[nom_indicateur]
est_croissance = "Croissance" in nom_indicateur
donnees = charger(fichier)

# Pays présents dans les données, dans l'ordre choisi ;
# un éventuel pays absent de ORDRE_PAYS est ajouté à la fin, par ordre alphabétique
pays_disponibles = set(donnees["pays"])
liste_pays = [p for p in ORDRE_PAYS if p in pays_disponibles] + sorted(
    pays_disponibles - set(ORDRE_PAYS)
)
with col_pays:
    pays = st.selectbox("Pays", liste_pays, index=0)  # index=0 : Congo par défaut

serie = donnees[donnees["pays"] == pays].sort_values("annee")
annee_min, annee_max = int(serie["annee"].min()), int(serie["annee"].max())
derniere_valeur = float(serie["valeur"].iloc[-1])

# --- 3. Emplacement des cartes de chiffres clés ---
# Les cartes s'affichent ici, en haut, mais on les remplit plus bas :
# elles dépendent des curseurs placés dans l'onglet « Prévision ».
zone_cartes = st.container()

# --- 4. Onglets ---

onglet_hist, onglet_prev, onglet_bt = st.tabs(
    ["Historique", "Prévision", "Le modèle a-t-il vu juste ?"]
)

# Onglet 1 : historique
with onglet_hist:
    fig_hist = go.Figure(courbe_reelle(serie, unite, decimales))
    afficher(mise_en_page(fig_hist, unite, zero=est_croissance))

# Onglet 2 : modèle de tendance et prévision
prevision_finale = None  # reste vide si le modèle ne peut pas être entraîné
with onglet_prev:
    st.caption(
        "On trace la droite qui passe au plus près des points choisis, "
        "puis on la prolonge dans le futur."
    )
    col_annees, col_horizon = st.columns(2)
    with col_annees:
        debut, fin = st.slider(
            "Années d'entraînement",
            min_value=annee_min, max_value=annee_max, value=(annee_min, annee_max),
        )
    with col_horizon:
        horizon = st.slider("Horizon (années)", min_value=1, max_value=5, value=3)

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
        prevision_finale = float(prevision[-1])
        marge = 2 * sigma

        fig_prev = go.Figure()
        # Bande : on trace le haut puis le bas en remplissant l'espace entre les deux
        fig_prev.add_trace(
            go.Scatter(
                x=np.concatenate([annees_futures, annees_futures[::-1]]),
                y=np.concatenate([haut, bas[::-1]]),
                fill="toself", fillcolor=BLEU_BANDE, line=dict(width=0),
                name="Marge d'erreur", hoverinfo="skip",
            )
        )
        fig_prev.add_trace(courbe_reelle(serie, unite, decimales))
        fig_prev.add_trace(
            go.Scatter(
                x=x, y=a * x + b, mode="lines", name="Tendance",
                line=dict(color=BLEU_VIF, width=1.5, dash="dot"),
                hovertemplate=infobulle("Tendance", unite, decimales),
            )
        )
        fig_prev.add_trace(
            go.Scatter(
                x=annees_futures, y=prevision, mode="lines+markers",
                name="Prévision", line=dict(color=BLEU_VIF, width=3),
                marker=dict(size=7),
                customdata=np.column_stack([bas, haut]),
                hovertemplate=(
                    f"Prévision : %{{y:,.{decimales}f}} {unite}"
                    f" (entre %{{customdata[0]:,.{decimales}f}}"
                    f" et %{{customdata[1]:,.{decimales}f}})<extra></extra>"
                ),
            )
        )
        afficher(mise_en_page(fig_prev, unite, zero=est_croissance))

        st.markdown(
            f"Sur {debut}-{fin}, la tendance est de "
            f"**{formater(a, unite_ecart, decimales + 1, signe=True)} par an**. "
            f"Prévision pour {annees_futures[-1]} : "
            f"**{formater(prevision_finale, unite, decimales)}** "
            f"(entre {formater(bas[-1], unite, decimales)} "
            f"et {formater(haut[-1], unite, decimales)})."
        )

    # Détails de la méthode, repliés par défaut pour ceux qui veulent en savoir plus
    with st.expander("Méthode et limites"):
        st.markdown(
            """
**Méthode.** La projection prolonge la tendance linéaire observée sur la période
d'entraînement choisie. La bande d'incertitude est calculée à partir de l'écart
entre les données réelles et la tendance.

**Limites.** Le modèle ne tient pas compte des chocs externes : variations des
prix des matières premières, crises sanitaires, économiques ou politiques.
Il ne peut donc pas anticiper une rupture comme celle de 2020.

**Évaluation.** La fiabilité est mesurée par backtesting (apprentissage sur
2000-2018, comparaison avec les valeurs réelles 2019-2025) à l'aide de
l'erreur absolue moyenne (MAE).

**Source.** Banque mondiale, Indicateurs du développement dans le monde
(licence CC BY 4.0).
            """
        )

# Onglet 3 : mini backtesting
mae = None  # reste vide s'il n'y a pas assez de données
with onglet_bt:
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
        fig_bt.add_trace(courbe_reelle(serie, unite, decimales))
        fig_bt.add_trace(
            go.Scatter(
                x=futur["annee"], y=prevu, mode="lines+markers",
                name=f"Prévu (appris jusqu'en {ANNEE_FIN_ENTRAINEMENT_BACKTEST})",
                line=dict(color=BLEU_VIF, width=2.5, dash="dash"),
                marker=dict(size=6),
                hovertemplate=infobulle("Prévu", unite, decimales),
            )
        )
        # Trait vertical : la « date » à laquelle le modèle fait sa prévision
        fig_bt.add_vline(
            x=ANNEE_FIN_ENTRAINEMENT_BACKTEST + 0.5, line_dash="dot",
            line_color="grey", line_width=1,
        )
        afficher(mise_en_page(fig_bt, unite, zero=est_croissance))

        st.markdown(
            f"👉 **En clair :** entre {int(futur['annee'].min())} et "
            f"{int(futur['annee'].max())}, le modèle s'est trompé en moyenne de "
            f"**{formater(mae, unite_ecart, decimales)}** par année, à la hausse "
            "ou à la baisse. Plus ce chiffre est petit, plus le modèle a vu juste."
        )

        # Tableau détaillé, replié par défaut pour ne pas encombrer l'écran
        with st.expander("Voir le détail année par année"):
            detail = pd.DataFrame(
                {
                    "Année": futur["annee"].astype(int).astype(str).to_numpy(),
                    "Réel": [formater(v, unite, decimales) for v in reel],
                    "Prévu": [formater(v, unite, decimales) for v in prevu],
                    "Écart": [
                        formater(v, unite_ecart, decimales, signe=True)
                        for v in reel - prevu
                    ],
                }
            )
            st.dataframe(detail, hide_index=True, width="stretch")

# --- 3 (suite). Remplissage des cartes de chiffres clés ---

with zone_cartes:
    # Unité courte des écarts, pour que le texte tienne dans les cartes
    unite_carte = "pts" if est_croissance else unite
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        f"Valeur {annee_max}",
        formater(derniere_valeur, unite, decimales),
        border=True,
        help="Dernière valeur connue (Banque mondiale).",
    )
    if prevision_finale is not None:
        # Variation par rapport à la dernière valeur connue
        if est_croissance:
            variation = formater(
                prevision_finale - derniere_valeur, unite_carte, decimales, signe=True
            )
        else:
            variation = formater(
                100 * (prevision_finale / derniere_valeur - 1), "%", 1, signe=True
            )
        c2.metric(
            f"Prévision {fin + horizon}",
            formater(prevision_finale, unite, decimales),
            delta=variation,
            border=True,
            help=f"Variation par rapport à la valeur {annee_max}.",
        )
        c3.metric(
            "Marge d'erreur",
            "± " + formater(marge, unite_carte, decimales),
            border=True,
            help="± 2 écarts-types des erreurs du modèle sur les années d'entraînement.",
        )
    else:
        c2.metric("Prévision", "—", border=True)
        c3.metric("Marge d'erreur", "—", border=True)
    c4.metric(
        "Erreur moyenne (MAE)",
        formater(mae, unite_carte, decimales) if mae is not None else "—",
        border=True,
        help=f"Écart moyen entre prévu et réel sur "
        f"{ANNEE_FIN_ENTRAINEMENT_BACKTEST + 1}-{annee_max} "
        "(onglet « Le modèle a-t-il vu juste ? »).",
    )

# --- 5. Pied de page ---

st.divider()
st.caption(
    "Source : [Banque mondiale, World Development Indicators]"
    "(https://data.worldbank.org/) — indicateurs NY.GDP.PCAP.KD et "
    "NY.GDP.MKTP.KD.ZG, licence [CC BY 4.0]"
    "(https://creativecommons.org/licenses/by/4.0/). "
    f"Code source : [GitHub]({LIEN_DEPOT})."
)
