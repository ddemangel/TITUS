# Publier TITUS soi-même

Le projet fonctionne localement avant toute mise en ligne. GitHub héberge le code. GitHub Pages peut héberger la démonstration. La distribution sur PyPI est une étape facultative indépendante.

## 1. Contrôler le contenu

Décompressez l’archive et ouvrez un Terminal dans le dossier `TITUS`. Le fichier `pyproject.toml`, le dossier `titus/` et le dossier masqué `.github/` se trouvent au même niveau. Sur Mac, utilisez **Commande + Maj + .** pour afficher les fichiers masqués dans le Finder.

```bash
ls -la
ls -la .github/workflows
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
python tools/canary.py
```

Pour une vérification native complète, installez les prérequis du [guide](GUIDE_FR.md) et exécutez `python tools/canary.py --native` puis `make test`. La page fournie dans `site/index.html` fonctionne dès la décompression. Son contenu est régénéré sur GitHub depuis `playground/`.

## 2. Créer le dépôt GitHub

1. Connectez-vous à GitHub et choisissez **New repository**.
2. Choisissez un dépôt vide, par exemple `TITUS`. Sélectionnez vous-même sa visibilité. Le README, la licence MIT et le fichier `.gitignore` sont déjà inclus.
3. Depuis le dossier décompressé, exécutez les commandes suivantes. Remplacez `VOTRE_COMPTE` par votre identifiant et adaptez le nom du dépôt si nécessaire.

```bash
git init -b main
git add .
git status --short
git diff --cached --stat
git ls-files .github action.yml pyproject.toml
```

Vérifiez la liste avant le premier envoi. Le dossier `.github` et ses quatre workflows doivent apparaître. Les fichiers `.pem`, `.env`, les bases locales, `.venv/`, `node_modules/`, `dist/` et `site/` sont exclus par `.gitignore`. Le dernier dossier contient la démo générée, disponible après reconstruction. Si vous avez ajouté des fichiers personnels, relisez-les avant de valider.

```bash
git commit -m "Release TITUS 0.2.0"
git remote add origin https://github.com/VOTRE_COMPTE/TITUS.git
git push -u origin main
```

Ouvrez **Actions → TITUS CI**. La validation teste plusieurs versions de Python, les programmes natifs dans Debian 13, l’installation des paquets, la démo et l’action locale. Si l’organisation limite les actions tierces, vérifiez les autorisations du dépôt. Le premier envoi ne publie aucun paquet sur PyPI.

### Présentation suggérée pour GitHub

**Description anglaise**

> A readable programming language with parameterized SQLite queries, ML-DSA signatures and ML-KEM encryption. Run it in Python or compile it to native code.

**Sujets**

`programming-language` · `interpreter` · `compiler` · `sqlite` · `post-quantum-cryptography` · `ml-dsa` · `ml-kem` · `python` · `c11`

Le logo d’origine est dans `assets/titus.webp`. Après le déploiement, ajoutez l’URL de la démo dans le champ **Website** du dépôt.

## 3. Publier la démo

1. Dans **Settings → Pages**, choisissez **GitHub Actions** comme source.
2. Dans **Actions → Deploy TITUS Playground**, choisissez **Run workflow** sur `main`.
3. Attendez la validation du navigateur puis le déploiement. Copiez l’URL renvoyée par GitHub Pages. Pour un dépôt projet classique, elle suit généralement la forme `https://VOTRE_COMPTE.github.io/TITUS/`.
4. Si vous souhaitez les mises à jour automatiques, créez la variable de dépôt `TITUS_PAGES` avec la valeur `true` dans **Settings → Secrets and variables → Actions → Variables**. Les modifications de la démo et de ses ressources sur `main` relanceront alors le déploiement.

Pour reconstruire la page sur votre machine avec Node.js 22 ou plus récent, lancez `make demo`. L’application générée embarque ses dépendances et les mentions de licence. Seul le contenu de `site/` est déployé. Aucun serveur Python, jeton ou clé privée n’est nécessaire.

## 4. Préparer une version GitHub

Le numéro de la distribution Python se trouve dans `titus/_version.py`. Après validation, créez une version dans **Releases → Draft a new release** avec le tag `v0.2.0` sur le commit testé. Pour proposer les paquets en téléchargement sur GitHub, récupérez l’artefact `titus-python` du workflow ou créez-le avec `make package`, puis joignez les deux fichiers de `dist/` à la release.

À chaque nouvelle version, harmonisez le numéro Python, la documentation et les métadonnées de la démo. Mettez à jour le journal des modifications. Une version déjà distribuée doit garder le même contenu.

## 5. Activer PyPI uniquement si souhaité

L’identifiant proposé est `titus-lang`. Les commandes publiques sont `titus` et `titusc`. La disponibilité du nom sur PyPI n’est ni réservée ni garantie. Vérifiez le nom et les droits avant d’activer la publication. Installez depuis votre propre dossier jusqu’à ce que votre version soit publiée.

1. Vérifiez que vous avez les droits pour publier le code, la marque et le visuel sous les conditions choisies. Confirmez le nom d’auteur et la licence dans `LICENSE` et `pyproject.toml`.
2. Créez l’environnement GitHub `pypi`. Ajoutez un contrôle d’approbation si votre plan le permet.
3. Déclarez le **Trusted Publisher** sur PyPI avec le compte ou l’organisation propriétaire, le nom exact du dépôt, le workflow `publish.yml` et l’environnement `pypi`. Pour un nouveau paquet, utilisez un éditeur en attente.
4. Créez la variable de dépôt `TITUS_PUBLISH_PYPI` avec la valeur `true` **avant** de publier la release définitive. Une préversion est ignorée. Si vous souhaitez uniquement publier sur GitHub, laissez cette variable absente.
5. Le workflow rejoue les contrôles, compare le tag aux deux fichiers produits puis utilise l’identité temporaire GitHub OIDC. Il ne demande aucun jeton PyPI dans le dépôt. Consultez le résultat dans **Actions**.

## 6. Réutiliser l’action

Le fichier `action.yml` de la racine fournit une action composite. Elle installe TITUS dans un environnement temporaire et lance `titus check` sur une source de confiance. La CI du dépôt l’utilise déjà.

```yaml
steps:
  - uses: actions/checkout@v6
    with:
      persist-credentials: false
  - uses: ./
    with:
      source: examples/shop.titus
```

Dans un autre dépôt, remplacez `./` par la référence de votre dépôt TITUS et un identifiant de commit vérifié. Choisissez un runner Linux. La vérification analyse le sous-ensemble natif et le schéma SQLite sans lancer le programme.

## 7. Avant une annonce publique

Ouvrez une fenêtre privée, suivez le README depuis un clone vierge, téléchargez un exemple de la démo puis lancez-le. Vérifiez les liens et activez le signalement privé des vulnérabilités si disponible. Présentez TITUS comme une version expérimentale. Les standards concernent les algorithmes utilisés. Une certification du langage et un audit externe restent des démarches distinctes.

[Documentation GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) · [Guide PyPA](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/) · [PyPI Trusted Publishers](https://docs.pypi.org/trusted-publishers/)
