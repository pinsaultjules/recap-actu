# Récap Actu

Les **10 infos à connaître**, chaque **mardi et jeudi matin**, en français, d'après les grands médias français et internationaux. C'est une application que tu installes sur ton téléphone (iPhone ou Android).

- **Toutes les 4 heures**, les titres de 16 médias sont relevés automatiquement : Le Monde, franceinfo, Le Figaro, Libération, France 24, RFI, La Croix, Courrier international, The Guardian, The New York Times, BBC News, The Washington Post, Financial Times, Al Jazeera, Deutsche Welle, Politico Europe.
- **Le mardi et le jeudi vers 5 h 20** (6 h 20 en été), une IA (Google Gemini, gratuite) repère les sujets les plus importants depuis l'édition précédente : du jeudi au mardi, puis du mardi au jeudi. Elle les résume en français.
- Pour chaque info, tu as : un résumé, **pourquoi c'est important**, les points **à retenir**, une **notion** expliquée et les **liens vers les articles** d'origine.
- Dans l'appli, tu peux filtrer France / Monde, cocher ce que tu as lu, relire les anciennes éditions et partager une info. Elle marche aussi **hors connexion**.

**Deuxième appli : Récap Agri, les marchés agricoles et alimentaires.** Elle s'installe à part (icône verte « A »), depuis l'adresse de Récap Actu suivie de `agri/`, par exemple `https://ton-pseudo.github.io/recap-actu/agri/`. Aux mêmes heures, elle reçoit sa propre édition de 10 infos, qui couvre les prix des matières premières agricoles (blé, maïs, colza, sucre, cacao, lait, viande…), les récoltes, la PAC, le commerce mondial, les crises sanitaires, l'agroalimentaire et les prix de l'alimentation. Elle s'appuie sur la presse agricole (Terre-net, La France Agricole, Web-agri, Réussir, Vitisphere, World Grain, Farm Progress, FoodNavigator, Just Food, Agriland, Grain Central), sur la FAO et sur les articles « agriculture et alimentation » des grands médias. Les flux sont listés dans `config/sources-agri.json`.

**Tout est gratuit** : l'hébergement et l'automatisation sur GitHub, et l'IA grâce à l'offre gratuite de Google Gemini (étape 4).

---

## Installation (une seule fois, environ 15 minutes)

### 1. Crée un compte GitHub (gratuit)

Va sur <https://github.com/signup> et crée un compte. Ton pseudo apparaîtra dans l'adresse de l'appli.

### 2. Crée le dépôt et envoie les fichiers

1. Sur GitHub, clique sur **+** (en haut à droite), puis sur **New repository**.
2. Nom du dépôt : `recap-actu`. Coche **Public** (obligatoire pour l'hébergement gratuit). Clique sur **Create repository**.
3. Sur la page suivante, clique sur le lien **uploading an existing file**.
4. Fais glisser **tout le contenu** du dossier du projet dans la page : les dossiers `.github`, `config`, `data`, `docs`, `recap` et les fichiers `README.md`, `requirements.txt`, `.gitignore`.
5. Clique sur **Commit changes**.

> Le dossier `.github` est indispensable : c'est lui qui contient l'automatisation. S'il n'apparaît pas dans la liste après l'envoi, crée-le à la main : **Add file → Create new file**, tape `.github/workflows/recap-actu.yml` comme nom, colle le contenu du fichier, puis **Commit changes**.

### 3. Active l'hébergement (GitHub Pages)

Dans ton dépôt : **Settings → Pages**. Sous « Build and deployment », choisis **Source : GitHub Actions**.

### 4. Ajoute la clé gratuite de l'IA (Google Gemini)

Avec la clé, l'IA rédige de vrais résumés, traduit les médias anglophones et ajoute le contexte, les points à retenir et les notions. Sans clé, l'appli fonctionne quand même en **édition simplifiée** : elle affiche les sujets les plus repris par les médias, avec le titre et le chapô d'un article français.

1. Va sur <https://aistudio.google.com/apikey> avec un compte Google. **Google demande d'avoir 18 ans** : si ce n'est pas ton cas, demande à un parent de créer la clé avec son compte.
2. Clique sur **Create API key** (ou « Créer une clé API ») et copie la clé.
   N'ajoute **pas** de moyen de paiement : sans facturation activée, la clé reste sur l'offre gratuite et **ne peut rien coûter**.
3. Dans ton dépôt GitHub : **Settings → Secrets and variables → Actions → New repository secret**.
   - Name : `GEMINI_API_KEY`
   - Secret : colle la clé
   - Clique sur **Add secret**.

La clé reste secrète : elle n'apparaît ni dans le code ni dans l'appli.

Bon à savoir :
- Les limites de l'offre gratuite suffisent largement pour 2 éditions par semaine. Si un modèle n'est plus disponible gratuitement, l'appli essaie automatiquement un autre modèle Gemini gratuit, puis passe en édition simplifiée en dernier recours.
- Avec l'offre gratuite, Google peut utiliser les textes envoyés pour améliorer ses produits. Ici, ce ne sont que des titres de journaux publics.
- Pour imposer un modèle précis : **Settings → Secrets and variables → Actions → onglet Variables**, crée `GEMINI_MODEL` (par exemple `gemini-2.5-flash`).

<details>
<summary>Option payante : utiliser Claude à la place</summary>

Crée un secret `ANTHROPIC_API_KEY` (clé de <https://console.anthropic.com>, avec du crédit) et supprime le secret `GEMINI_API_KEY`. Coût estimé : 3 à 5 $ par mois avec `claude-opus-5-5`, quelques centimes avec `claude-haiku-5-5` (variable `CLAUDE_MODEL`). Si les deux clés sont présentes, Gemini est utilisé.
</details>

### 5. Lance la première édition

1. Ouvre l'onglet **Actions** du dépôt. Si GitHub le demande, clique sur le bouton vert pour autoriser les workflows.
2. Dans la liste de gauche, clique sur **Récap Actu**, puis sur **Run workflow**. Garde `edition` et clique sur **Run workflow**.
3. Attends 2 à 4 minutes : deux coches vertes apparaissent (« Titres et édition », puis « Publier l'application »).
4. L'adresse de ton appli s'affiche sous « Publier l'application ». Tu la retrouves aussi dans **Settings → Pages**. Elle ressemble à :
   **`https://ton-pseudo.github.io/recap-actu/`**

Ensuite, plus rien à faire : les éditions arrivent toutes seules le mardi et le jeudi.

### 6. Installe l'appli sur ton téléphone

- **iPhone** : ouvre l'adresse dans **Safari**, touche **Partager** (le carré avec une flèche), puis **Sur l'écran d'accueil** et **Ajouter**.
- **Android** : ouvre l'adresse dans **Chrome**, touche le menu **⋮**, puis **Installer l'application** (ou « Ajouter à l'écran d'accueil »).

L'icône rouge « R » apparaît sur ton écran d'accueil, comme une appli normale.

---

## Au quotidien

- Ouvre l'appli le mardi et le jeudi : un point rouge sur l'onglet **Édition** signale une nouvelle édition.
- Touche **J'ai lu** sous chaque info : la barre en haut montre ta progression (par exemple 7/10).
- **Sources** : déplie la liste pour ouvrir les articles d'origine. La mention **EN** signale un article en anglais.
- **Archives** : toutes les éditions précédentes, rangées par mois.
- Tu peux imprimer une édition pour réviser : les sources s'affichent en entier sur papier.

## Personnaliser (facultatif)

- **Les médias surveillés** : `config/sources.json` (Actu) et `config/sources-agri.json` (Agri). Ajoute ou retire un flux RSS, ou mets `"actif": false`. Dans l'édition Agri, `"filtre": true` signale un flux généraliste dont on ne garde que les articles sur l'agriculture et l'alimentation (mots-clés dans `recap/rubriques.py`).
- **Les horaires** : les deux lignes `cron` en haut de `.github/workflows/recap-actu.yml`. Attention, elles sont en heure UTC (Paris = UTC+1 en hiver, UTC+2 en été).
- **Ce que l'IA doit faire** : les consignes sont dans `recap/ia.py`, variables `CONSIGNES` (Actu) et `CONSIGNES_AGRI` (Agri).

## En cas de souci

- **« Édition simplifiée » alors que tu as mis une clé** : le bandeau en haut de l'édition donne la raison (clé refusée, aucun modèle gratuit disponible…). Vérifie le secret `GEMINI_API_KEY`, ou recrée une clé sur Google AI Studio.
- **Pas d'édition un mardi ou un jeudi** : regarde l'onglet **Actions**. GitHub retarde parfois les tâches programmées de quelques minutes. Si une exécution est rouge, clique dessus pour voir l'erreur, puis relance-la avec **Re-run jobs**. Tu peux aussi lancer une édition à tout moment avec **Run workflow**.
- **Le workflow a été désactivé** : c'est rare, car le dépôt est mis à jour toutes les 4 heures. Réactive-le dans **Actions → Récap Actu → Enable workflow**.
- **L'appli affiche une ancienne version** : ferme-la complètement puis rouvre-la. Elle se met à jour en arrière-plan.

## Comment c'est fait

| Élément | Rôle |
|---|---|
| `recap/collecte.py`, `recap/flux.py` | Relevé des flux RSS toutes les 4 h. Les titres sont gardés 10 jours dans `data/titres/` et `data/titres-agri/`. |
| `recap/rubriques.py` | Les deux éditions (Actu et Agri) : leurs flux, leurs dossiers et leurs consignes. |
| `recap/classement.py` | Repère les sujets traités par plusieurs médias, y compris entre le français et l'anglais, et estime leur importance (présence en une, nombre de médias). |
| `recap/gemini.py` | Envoie à Gemini (offre gratuite) les 600 articles les plus mis en avant et reçoit les 10 infos au format JSON. Essaie plusieurs modèles gratuits si besoin. |
| `recap/ia.py` | Les consignes et le format communs, et l'option payante Claude. |
| `recap/edition.py` | Calcule la période (jeudi → mardi, mardi → jeudi) et écrit les éditions dans `docs/editions/`. Sans IA, il fait une sélection automatique (mode simple). |
| `docs/`, `docs/agri/` | Les deux applications installables (PWA), Récap Actu et Récap Agri, qui partagent `app.js` et `app.css` : HTML, CSS et JavaScript sans framework, avec un service worker pour le mode hors connexion. |
| `.github/workflows/recap-actu.yml` | L'automatisation : relevés, éditions, publication sur GitHub Pages. |

Pour tester sur un ordinateur avec Python 3.10 ou plus récent :

```
python -m recap collecte
python -m recap edition --sans-ia
python -m recap edition --prompt demande.txt
python -m http.server 8000 --directory docs
```

La troisième commande écrit la demande destinée à Claude sans l'envoyer. La quatrième affiche l'appli sur http://localhost:8000.

## Limites à connaître

- L'IA travaille à partir des **titres et chapôs** des articles, pas des articles complets (beaucoup sont payants). Elle a pour consigne de ne rien inventer, mais elle peut se tromper. **Pour un devoir ou un exposé, vérifie toujours les faits dans les sources.**
- Le dépôt est public : le code et les titres collectés sont visibles par tous. Aucune donnée personnelle n'y est stockée. Ce que tu coches comme « lu » reste sur ton téléphone.
- L'appli reprend uniquement des titres, des chapôs et des liens, comme un lecteur RSS, et renvoie toujours vers les articles des médias.
