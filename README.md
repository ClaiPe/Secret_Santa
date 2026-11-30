# 🎅 Secret Santa

Petite application Streamlit de tirage au sort Secret Santa, **sans base de données** : le résultat du tirage est stocké uniquement dans des liens personnels chiffrés (AES-256-GCM, qui donne des liens courts). La page d'administration n'affiche jamais qui offre à qui : l'organisatrice peut participer sans être spoilée.

## Fonctionnement

1. L'organisatrice ouvre l'application (sans paramètre), saisit le mot de passe, puis les noms (un par ligne).
2. « Draw names » génère un tirage où personne ne se tire soi-même.
3. Chaque participant reçoit son lien personnel `https://<app>.streamlit.app/?t=<token>`, qui affiche uniquement son destinataire.

> ⚠️ Chaque nouveau tirage crée de nouveaux liens : en cas de nouveau tirage, renvoyer à tout le monde son nouveau lien.

## 1. Générer une clé de chiffrement

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Cette commande produit 32 octets aléatoires encodés en base64, utilisés comme clé AES-256 (le secret s'appelle `FERNET_KEY` pour des raisons historiques).

> ⚠️ **Ne JAMAIS changer la `FERNET_KEY` après avoir envoyé les liens**, sinon ils ne fonctionneront plus.

## 2. Lancer en local

```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Remplir `.streamlit/secrets.toml` (ce fichier est ignoré par git) :

```toml
FERNET_KEY = "la-clé-générée-à-l-étape-1"
ADMIN_PASSWORD = "un-mot-de-passe-solide"
APP_URL = "http://localhost:8501"
```

Puis :

```bash
streamlit run app.py
```

Tests :

```bash
pip install pytest
pytest
```

## 3. Déployer sur Streamlit Community Cloud

1. Pousser le dépôt sur GitHub (sans `secrets.toml`).
2. Sur [share.streamlit.io](https://share.streamlit.io), cliquer sur **Create app**, choisir le dépôt, la branche `main` et le fichier `app.py`.
3. Dans **Advanced settings → Secrets**, coller le contenu de votre `secrets.toml`, en mettant dans `APP_URL` l'adresse publique de l'application (par ex. `https://mon-secret-santa.streamlit.app`).
4. Déployer. Les secrets restent modifiables ensuite via **Settings → Secrets** de l'application — mais, encore une fois, ne pas toucher à `FERNET_KEY` une fois les liens envoyés.
