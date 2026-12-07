# 💳 Wallet - Service de gestion de portefeuille numérique

> Projet Python réalisé dans le cadre de la formation Python pour les débutants

> Le but de ce projet est de mettre en pratique les éléments acquis tout au long du cours de développement avec le langage de programmation Python.

### 📚 Formateur: Arnaud ADJIMON F.

### 🏛️ Organisme: QAVAA INNOVATE

## 💡Contexte du Projet

**Wallet project** est une API REST qui offre et simule les services d'un portefeuille numérique. Elle nous permet de créer un compte client, de lui ouvrir un compte bancaire numérique (soit courant ou épargne) et de gérer son portefeuille numérique (faire un dépôt ou un retrait, réaliser des transactions dont des virements entre plusieurs comptes).

---

## 🛠 Stack Technique

* **Backend :** Python, FastAPI.
* **Base de données :** SQLite (Fichier local).
* **Authentification :** JWT (Access & Refresh Tokens), Bcrypt (Hashage mots de passe).
* **Outils :** httpx2 pour l'appel aux services externes de conversion de devise

---

## 🚀 Fonctionnalités Clés

### 1. Authentification Sécurisée
* **Connexion client :** Validation des champs et mots de passe (min 6 caractères).
* **Sécurité Backend :** Les mots de passe sont hashés avec `bcrypt` avant stockage SQL.

### 2. Gestion des Comptes clients et bancaires (CRUD)
* **Création :** Ouverture d'un compte client et d'un compte numérique 'Courant' ou 'Epargne'.
* **Lecture :**
    * **Liste :** Récupérer la liste de tous mes comptes.
    * **Détail :** Consulter les informations d'un compte (client et bancaire).
* **Mise à jour :** Modifier les informations de mon compte client.
* **Suppression :** Suppression d'un compte.

---

## ✅ Recommandations

Ce projet constitue la base sur laquelle vous devez appuyer pour développer les fonctionnalités qui vous sont demandés. Vous devez donc le clonez, le parcourir, améliorer le code et gérer les exceptions si besoin.

---

## ⚙️ Installation et gestion des dépendances

### Pré-requis
* Python 3.13.1 ou plus

* Installation des dépendances

```bash
# Pointer sur le repertoire du projet
cd wallet-project

# Créer et activer l'environnement virtuel

# Windows
python -m venv env
cd env/Scripts
activate.bat

# Revenir au répertoire projet
cd ../..

# Linux
python3 -m venv env
source env/bin/activate

# Installation des dépendances
pip install -r requirements.txt
```

### 1. Démarrer le Backend (API)

```bash
# Lancer le serveur qui tourne par défaut sur le port 8000
uv run fastapi dev
```

### 2. Consulter la documentation du projet
Ouvrez l'url de connexion qui s'affiche dans votre terminal:
 
* Pour accéder au Swagger : `http://127.0.0.1:8000/docs`
* Pour voir les modèles : `http://127.0.0.1:8000/redoc`


### 3. Lancer l'Application Mobile

* Créer le fichier .env

* Copier les variables d'environnements du fichier .env.sample et placez dans le nouveau fichier .env

* Mettez à jour la `SECRET_KEY`. Vous pouvez également définir des valeurs pour `OVERDRAFT_LIMIT` et `INTEREST_RATE`

**NB :** `OVERDRAFT_LIMIT` représente la valeur fixe ou la limite de découvert pou un compte courant. `INTEREST_RATE` représente le taux d'intérêt qui sera utilisé pour le calcul des bénéfices à reverser sur le compte épargne. Ces données sont de type `float`

### Lien GitHub : [arnaud2210 github](https://github.com/arnaud2210/wallet-project)
