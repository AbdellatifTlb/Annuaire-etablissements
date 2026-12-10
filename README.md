## À propos du projet

**Annuaire des établissements scolaires** est une application interactive développée avec Python et Streamlit. Elle permet de parcourir un fichier CSV d’établissements, de retrouver une école et d’explorer les données grâce à des indicateurs, des graphiques et une carte.

L’interface adopte un thème inspiré de l’univers scolaire, avec une photo d’illustration et une palette rouge, jaune et bleue. La photo est créditée dans l’application.

### Fonctionnalités

- Recherche par nom, identifiant, commune, adresse ou coordonnées de contact.
- Filtres combinables par région, département, type, statut, état et services.
- Tableau de bord avec indicateurs et graphiques présentant les établissements.
- Annuaire paginé avec une fiche détaillée pour chaque établissement.
- Carte des établissements disposant de coordonnées valides.
- Favoris conservés pendant la session et exportables en CSV.
- Export des résultats filtrés.
- Contrôles de qualité qui signalent les identifiants ou noms absents et les identifiants répétés, sans supprimer les données.
- Onglet **« Méthode Python »** expliquant le traitement des données et comparant trois méthodes pour compter les établissements ouverts par département : boucle Python, `pandas.apply` et calcul vectorisé.

### Données

L’application charge par défaut `annuaire_complet.csv` depuis le dossier `Downloads`. Il est également possible de téléverser un autre fichier CSV compatible.

Le fichier de données n’est pas inclus dans le dépôt. Il faut donc fournir un CSV pour utiliser l’application avec des données. Les identifiants sont conservés comme du texte afin de préserver les zéros initiaux. Les coordonnées manquantes ou invalides ne sont pas inventées.

### Technologies

- Python
- Streamlit
- Pandas
- Plotly

### Lancer l’application

Après avoir installé les dépendances indiquées dans `requirements.txt` :

```powershell
python -m streamlit run app.py
