# Croissance du PIB 2000-2025 : Sénégal, Côte d'Ivoire, Congo, Gabon, France, États-Unis, Chine

Petite analyse de données de la Banque mondiale, avec une app où chacun peut tester un modèle de tendance simple.

**Lien vers l'app : (à compléter)**

![Graphique : PIB par habitant et croissance du PIB, 2000-2025](images/graphique.png)

## 3 enseignements

1. **Covid 2020 : un choc pour tout le monde.** La France recule de 7,4 % et les États-Unis de 2,1 %. Le Congo perd 6,3 % et le Gabon 1,8 %. La Côte d'Ivoire (+0,7 %), le Sénégal (+1,3 %) et la Chine (+2,3 %) restent juste au-dessus de zéro. En 2021, presque tous rebondissent.
2. **Congo 2015-2017 : la chute du pétrole.** Après la baisse du prix du baril en 2014, la croissance du Congo passe de +6,6 % (2014) à -8,7 % (2016) puis -5,6 % (2017). Le PIB par habitant tombe d'environ 2 490 USD en 2014 à 1 680 USD en 2025 : il n'est pas encore remonté.
3. **La Chine ralentit.** Sa croissance passe de 14,2 % en 2007 à environ 7 % vers 2015, puis à 5 % en 2024-2025. Elle reste quand même rapide : le PIB par habitant chinois a été multiplié par 6 environ depuis 2000 (de 2 240 à 13 790 USD).

## Méthode

- **Données :** deux indicateurs de la Banque mondiale, téléchargés une seule fois avec `telecharger_donnees.py` :
  - `NY.GDP.PCAP.KD` : PIB par habitant, en dollars constants de 2015 (sans l'effet de l'inflation) ;
  - `NY.GDP.MKTP.KD.ZG` : croissance annuelle du PIB, en %.
- **Graphique :** en haut, échelle logarithmique pour comparer des pays aux niveaux très différents ; en bas, croissance annuelle.
- **Modèle de l'app :** une régression linéaire (une droite `valeur = a × année + b`). La bande d'incertitude vaut ± 2 écarts-types des erreurs passées du modèle.
- **Backtesting :** le modèle apprend sur 2000-2018, prévoit 2019-2025, et on mesure l'erreur absolue moyenne (MAE) par rapport aux vraies valeurs.
- **Limites :** c'est une démo pédagogique, pas une prévision officielle. Le modèle ne connaît ni le prix du pétrole ni les crises. Les chiffres des dernières années sont parfois révisés par la Banque mondiale (données téléchargées en décembre 2026).

## Lancer le projet en local (Windows, cmd)

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python telecharger_donnees.py
streamlit run app.py
```

L'app lit seulement les fichiers du dossier `data/` : elle n'appelle jamais l'API.

## Source et licence

Données : [Banque mondiale, World Development Indicators](https://data.worldbank.org/), sous licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
