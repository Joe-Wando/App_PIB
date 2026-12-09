"""
Télécharge les données de la Banque mondiale et produit le graphique.

À lancer UNE seule fois en local :
    python telecharger_donnees.py

Résultats :
    data/pib_par_habitant.csv   (colonnes : pays, annee, valeur)
    data/croissance.csv         (colonnes : pays, annee, valeur)
    images/graphique.png        (graphique à 2 panneaux)

L'application Streamlit lit seulement ces CSV : elle n'appelle jamais l'API.
"""

import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # pas de fenêtre : on enregistre seulement l'image
import matplotlib.pyplot as plt
import pandas as pd
import requests

# --- Paramètres ---------------------------------------------------------------

# Adresse de l'API (le {code} est remplacé par le code de l'indicateur)
URL_API = (
    "https://api.worldbank.org/v2/country/SEN;CIV;COG;GAB;FRA;USA;CHN"
    "/indicator/{code}"
)
PARAMETRES = {"format": "json", "date": "2000:2025", "per_page": 1000}

TIMEOUT_SECONDES = 90  # l'API est souvent lente
NOMBRE_ESSAIS = 3
PAUSE_ENTRE_ESSAIS = 10  # secondes

# Indicateurs voulus : code Banque mondiale -> nom du fichier CSV
INDICATEURS = {
    "NY.GDP.PCAP.KD": "pib_par_habitant.csv",  # PIB par habitant (USD constants 2015)
    "NY.GDP.MKTP.KD.ZG": "croissance.csv",  # Croissance du PIB (% annuel)
}

# Noms des pays en français (l'API renvoie les noms en anglais)
NOMS_PAYS = {
    "SEN": "Sénégal",
    "CIV": "Côte d'Ivoire",
    "COG": "Congo",
    "GAB": "Gabon",
    "FRA": "France",
    "USA": "États-Unis",
    "CHN": "Chine",
}

# Dossiers de sortie, placés à côté de ce script
DOSSIER = Path(__file__).resolve().parent
DOSSIER_DATA = DOSSIER / "data"
DOSSIER_IMAGES = DOSSIER / "images"


# --- Fonctions ----------------------------------------------------------------


def appeler_api(code_indicateur):
    """Appelle l'API avec plusieurs essais et renvoie la liste des observations."""
    url = URL_API.format(code=code_indicateur)
    for essai in range(1, NOMBRE_ESSAIS + 1):
        try:
            print(f"  Essai {essai}/{NOMBRE_ESSAIS} pour {code_indicateur}...")
            reponse = requests.get(url, params=PARAMETRES, timeout=TIMEOUT_SECONDES)
            reponse.raise_for_status()
            contenu = reponse.json()
            # L'API renvoie [métadonnées, données] ; en cas d'erreur, un message
            if not isinstance(contenu, list) or len(contenu) < 2 or contenu[1] is None:
                raise ValueError(f"Réponse inattendue de l'API : {contenu}")
            return contenu[1]
        except (requests.RequestException, ValueError) as erreur:
            print(f"  Échec : {erreur}")
            if essai < NOMBRE_ESSAIS:
                print(f"  Nouvelle tentative dans {PAUSE_ENTRE_ESSAIS} s...")
                time.sleep(PAUSE_ENTRE_ESSAIS)
    raise RuntimeError(
        f"Impossible de récupérer {code_indicateur} après {NOMBRE_ESSAIS} essais."
    )


def vers_tableau(observations):
    """Transforme la réponse de l'API en tableau propre : pays, annee, valeur."""
    lignes = []
    for obs in observations:
        if obs.get("value") is None:
            continue  # année sans donnée : on l'ignore
        code_pays = obs["countryiso3code"]
        lignes.append(
            {
                "pays": NOMS_PAYS.get(code_pays, obs["country"]["value"]),
                "annee": int(obs["date"]),
                "valeur": float(obs["value"]),
            }
        )
    tableau = pd.DataFrame(lignes)
    return tableau.sort_values(["pays", "annee"]).reset_index(drop=True)


def dessiner_graphique(pib, croissance, chemin):
    """Dessine le graphique à 2 panneaux et l'enregistre en PNG."""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 10), sharex=True)

    for pays in NOMS_PAYS.values():
        # Les pays africains en trait plein, les autres en pointillés
        style = "-" if pays in ("Sénégal", "Côte d'Ivoire", "Congo", "Gabon") else "--"
        d1 = pib[pib["pays"] == pays]
        d2 = croissance[croissance["pays"] == pays]
        ax1.plot(d1["annee"], d1["valeur"], style, linewidth=2, label=pays)
        ax2.plot(d2["annee"], d2["valeur"], style, linewidth=1.8, label=pays)

    # Panneau 1 : échelle logarithmique pour comparer des niveaux très différents
    ax1.set_yscale("log")
    ax1.set_title("PIB par habitant (USD constants 2015, échelle log)", loc="left")
    ax1.set_ylabel("USD par habitant")
    ax1.grid(True, which="major", alpha=0.3)
    # Légende unique sous le titre général, pour ne cacher aucune courbe
    fig.legend(
        *ax1.get_legend_handles_labels(),
        loc="upper center", bbox_to_anchor=(0.5, 0.955),
        ncol=7, fontsize=9, frameon=False,
    )

    # Panneau 2 : croissance annuelle, avec la ligne zéro et la zone Covid
    ax2.axhline(0, color="black", linewidth=0.8)
    ax2.axvspan(2019.5, 2020.5, color="grey", alpha=0.15)
    ax2.text(2020, ax2.get_ylim()[1] * 0.9, "Covid", ha="center", fontsize=9)
    ax2.set_title("Croissance annuelle du PIB (%)", loc="left")
    ax2.set_ylabel("%")
    ax2.set_xlabel("Année")
    ax2.grid(True, alpha=0.3)

    fig.suptitle(
        "Croissance du PIB 2000-2025 : Sénégal, Côte d'Ivoire, Congo, Gabon, "
        "France, États-Unis, Chine",
        fontsize=13,
        fontweight="bold",
    )
    fig.text(
        0.01,
        0.005,
        "Source : Banque mondiale, World Development Indicators (CC BY 4.0)",
        fontsize=8,
        color="grey",
    )
    fig.tight_layout(rect=(0, 0.02, 1, 0.935))
    fig.savefig(chemin, dpi=150)
    plt.close(fig)


# --- Programme principal ------------------------------------------------------


def main():
    DOSSIER_DATA.mkdir(exist_ok=True)
    DOSSIER_IMAGES.mkdir(exist_ok=True)

    tableaux = {}
    for code, nom_fichier in INDICATEURS.items():
        print(f"Téléchargement de {code}...")
        tableau = vers_tableau(appeler_api(code))
        chemin = DOSSIER_DATA / nom_fichier
        tableau.to_csv(chemin, index=False, encoding="utf-8")
        print(
            f"  -> {len(tableau)} lignes enregistrées dans {chemin.name} "
            f"(années {tableau['annee'].min()}-{tableau['annee'].max()})"
        )
        tableaux[code] = tableau

    chemin_image = DOSSIER_IMAGES / "graphique.png"
    dessiner_graphique(
        tableaux["NY.GDP.PCAP.KD"], tableaux["NY.GDP.MKTP.KD.ZG"], chemin_image
    )
    print(f"Graphique enregistré dans images/{chemin_image.name}")


if __name__ == "__main__":
    main()
