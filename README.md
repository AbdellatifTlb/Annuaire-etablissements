# Annuaire des établissements scolaires

Application Streamlit indépendante pour consulter et analyser les établissements du fichier `annuaire_complet.csv`.

## Tableau de bord et fonctions

- Indicateurs qui suivent les filtres : nombre d’établissements, établissements ouverts, fiches avec téléphone et établissements géolocalisés.
- Visualisations lisibles : barres classées par type et par service, points classés par région, anneau public/privé, courbe des décennies d’ouverture et classement horizontal des 15 départements; une carte géographique complète le tableau de bord dans son onglet.
- Recherche rapide par nom, identifiant, commune, code postal, adresse ou contact.
- Filtres combinables par région, département, type, statut, état, commune et services.
- Annuaire paginé avec une fiche détaillée qui affiche tous les champs disponibles pour l’établissement.
- Carte des coordonnées présentes dans le fichier, sans emplacement inventé pour les coordonnées manquantes.
- Export CSV des résultats actuellement filtrés.
- Collection de favoris par fichier, avec retrait et export CSV des établissements enregistrés.
- Bouton pour effacer d’un seul geste tous les filtres actifs.
- Boutons de filtrage rapide par établissements ouverts, fiches avec téléphone et établissements géolocalisés.
- Photo locale d’une classe dans l’en-tête et en fond animé discret, avec respect du réglage « réduire les animations » et sans chargement d’image externe.
- Les graphiques affichent les effectifs exacts; le classement des départements permet la multi-sélection et la sélection directe des barres ou de zones.
- Onglet « Méthode Python » : étapes de lecture et de contrôle, résumé de la qualité des données et comparaison mesurée de trois algorithmes de comptage.

Les favoris restent disponibles pendant la session Streamlit en cours. Ils ne modifient pas le fichier source et sont associés au fichier chargé.
L’atelier compare une boucle Python, `pandas.apply` et une agrégation vectorisée sur un échantillon déterministe de 10 000 lignes maximum. Il vérifie d’abord que les trois approches produisent les mêmes effectifs; les durées sont indicatives et dépendent de l’environnement.
La [photo d’illustration](https://images.unsplash.com/photo-1509062522246-3755977927d7) provient d’Unsplash et est utilisée selon la [licence Unsplash](https://unsplash.com/license).

## Prérequis

Python 3.10 ou plus récent et le fichier `annuaire_complet.csv` dans le dossier `Downloads` de votre compte Windows. L’application le détecte automatiquement. Pour conserver le CSV ailleurs, indiquez son chemin avec `ANNUAIRE_CSV_PATH`.

Le fichier CSV original est lu directement et n’est ni copié ni modifié par l’application. Les identifiants sont conservés comme du texte. Le lecteur accepte les séparateurs courants, détecte l’UTF-8 ou le Windows-1252 et traite les octets invalides sans bloquer toute l’importation.

## Installation sous Windows (PowerShell)

Depuis le dossier `annuaire_etablissements_app` :

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Si l’activation PowerShell est bloquée, utilisez directement l’interpréteur de l’environnement :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Démarrage

```powershell
python -m streamlit run app.py
```

Ouvrez l’adresse locale affichée par Streamlit (habituellement `http://localhost:8501`). Pour utiliser un autre fichier, chargez-le dans la barre latérale. Si le fichier fourni n’est pas à son emplacement par défaut, vous pouvez définir `ANNUAIRE_CSV_PATH` avant le démarrage :

```powershell
$env:ANNUAIRE_CSV_PATH = "C:\chemin\vers\mon_annuaire.csv"
python -m streamlit run app.py
```

## Vérification

```powershell
python -m unittest discover -s tests -v
```
