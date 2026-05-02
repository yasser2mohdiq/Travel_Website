# Plateforme de Gestion des Réservations de Voyages

Une application web complète pour la gestion des réservations de voyages, développée avec Django et Django REST Framework.

## Fonctionnalités Principales

- Gestion des offres de voyages
- Système de réservation en ligne
- Gestion des options et itinéraires
- Notifications automatiques
- Interface administrateur
- Système de paiement sécurisé

## Prérequis

- Python 3.8+
- PostgreSQL
- pip

## Installation

1. Cloner le repository
```bash
git clone [url-du-repo]
cd travel_django
```

2. Créer un environnement virtuel
```bash
python -m venv venv
source venv/bin/activate  # Sur Windows: venv\Scripts\activate
```

3. Installer les dépendances
```bash
pip install -r requirements.txt
```

4. Configurer les variables d'environnement
Créer un fichier `.env` à la racine du projet et ajouter :
```
SECRET_KEY=votre_clé_secrète
DEBUG=True
DATABASE_URL=votre_url_de_base_de_données
STRIPE_SECRET_KEY=votre_clé_stripe
AWS_ACCESS_KEY_ID=votre_clé_aws
AWS_SECRET_ACCESS_KEY=votre_clé_secrète_aws
```

5. Appliquer les migrations
```bash
python manage.py migrate
```

6. Créer un superutilisateur
```bash
python manage.py createsuperuser
```

7. Lancer le serveur
```bash
python manage.py runserver
```

## Structure du Projet

- `travel/` - Configuration principale du projet Django
- `accounts/` - Gestion des utilisateurs et authentification
- `trips/` - Gestion des voyages et réservations
- `notifications/` - Système de notifications
- `api/` - Points d'entrée de l'API REST

## Rôles Utilisateurs

1. **Utilisateur Standard**
   - Recherche et réservation de voyages
   - Gestion du profil personnel
   - Consultation des réservations

2. **Agent de Voyage**
   - Gestion des offres de voyages
   - Gestion des réservations
   - Suivi des clients

3. **Administrateur**
   - Gestion complète du système
   - Rapports et statistiques
   - Configuration du système

## Contribution

Pour contribuer au projet, veuillez suivre les étapes suivantes :
1. Forker le projet
2. Créer une branche pour votre fonctionnalité
3. Commiter vos changements
4. Pousser vers la branche
5. Créer une Pull Request

## Licence

Ce projet est sous licence MIT. 