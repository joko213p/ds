# 🤖 Guide complet — Bot Telegram TikTok Downloader

---

## 📦 Ce que contient ce dossier

| Fichier | Rôle |
|---|---|
| `bot.py` | Le code principal du bot |
| `requirements.txt` | Les bibliothèques Python nécessaires |
| `railway.toml` | La configuration pour héberger le bot 24h/24 |

---

## 🛠️ ÉTAPE 1 — Créer ton bot Telegram (5 min)

1. Ouvre **Telegram** sur ton téléphone ou PC
2. Cherche **@BotFather** dans la barre de recherche
3. Envoie `/newbot`
4. Choisis un **nom** (ex : `TikTok Downloader`)
5. Choisis un **identifiant** qui se termine par `bot` (ex : `montiktok_dl_bot`)
6. BotFather te donne un **token** — note-le, tu en auras besoin !
   → Ressemble à ceci : `7123456789:AAFsomethingLong-abc123`

---

## 🐙 ÉTAPE 2 — Mettre le code en ligne sur GitHub (gratuit)

> GitHub est une sorte de "clé USB en ligne" pour stocker du code.

1. Va sur https://github.com et crée un compte gratuit
2. Clique sur **"New repository"** (bouton vert)
3. Nomme-le `tiktok-telegram-bot`
4. Laisse-le **Public**
5. Clique **Create repository**
6. Sur la page qui s'affiche, clique **"uploading an existing file"**
7. **Glisse-dépose** les 3 fichiers : `bot.py`, `requirements.txt`, `railway.toml`
8. Clique **Commit changes**

---

## 🚂 ÉTAPE 3 — Héberger le bot 24h/24 sur Railway (gratuit)

> Railway est une plateforme cloud qui fait tourner ton bot en permanence.

1. Va sur https://railway.app
2. Clique **"Login with GitHub"** et connecte-toi avec ton compte GitHub
3. Clique **"New Project"** → **"Deploy from GitHub repo"**
4. Sélectionne ton dépôt `tiktok-telegram-bot`
5. Railway détecte automatiquement que c'est un projet Python ✅

### ➕ Ajouter ton token Telegram

6. Dans ton projet Railway, clique sur le service créé
7. Va dans l'onglet **"Variables"**
8. Clique **"New Variable"**
9. Mets :
   - **Nom** : `BOT_TOKEN`
   - **Valeur** : ton token copié depuis BotFather
10. Clique **Add**

Railway redémarre automatiquement le bot avec ton token. ✅

---

## ✅ ÉTAPE 4 — Tester ton bot

1. Retourne sur Telegram
2. Cherche ton bot par son identifiant (ex : `@montiktok_dl_bot`)
3. Envoie `/start`
4. Envoie un lien de profil TikTok, ex :
   `https://www.tiktok.com/@nomducompte`
5. Le bot télécharge et t'envoie toutes les vidéos ! 🎉

---

## 💡 Notes importantes

- **Limite de taille** : Telegram accepte les fichiers jusqu'à **50 Mo** par vidéo. Les vidéos plus lourdes sont automatiquement ignorées.
- **Profils publics uniquement** : Le bot ne peut télécharger que les vidéos de comptes TikTok **publics**.
- **Gratuit** : Railway offre environ **$5 de crédits gratuits par mois**, largement suffisant pour faire tourner ce bot (il consomme environ $1-2/mois).
- **24h/24** : Le bot reste en ligne en permanence, même quand tu fermes ton téléphone.

---

## 🆘 Problèmes fréquents

| Problème | Solution |
|---|---|
| Le bot ne répond pas | Vérifie que le `BOT_TOKEN` est bien ajouté dans Railway |
| "Profil introuvable" | Le compte TikTok est peut-être privé |
| Vidéos non reçues | La vidéo dépasse 50 Mo (limite Telegram) |
| Bot planté | Railway le redémarre automatiquement |

---

## 📞 Commandes disponibles

- `/start` → Message de bienvenue
- `/help` → Aide et instructions
- Envoyer un lien TikTok → Télécharge toutes les vidéos du profil
