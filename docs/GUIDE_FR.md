# TITUS 0.2.0 • Guide utilisateur

**TITUS is the ultimate simplicity**

En quelques minutes, vous allez exécuter un programme, rechercher un utilisateur avec SQLite et vérifier qu’un message signé a conservé son contenu. Vous pourrez ensuite compiler ces programmes et retrouver vos clés après la fermeture du processus.

[Publier sur GitHub](PUBLICATION_FR.md) · [Détails cryptographiques](CRYPTO.md) · [Résultats de validation](VALIDATION.md) · [Manuel anglais](../MANUAL.md)

## 1. Premier essai sans installation

Ouvrez `site/index.html` dans un navigateur récent depuis l’archive complète. Trois expériences sont disponibles en français et en anglais.

1. Dans **Signature**, comparez deux montants. Observez `True`, puis `False`. Rendez les textes identiques. Les deux vérifications deviennent positives.
2. Dans **Chiffrement**, saisissez une courte note fictive. Exécutez deux fois. L’extrait chiffré change, le texte déchiffré reste identique.
3. Dans **Requête SQL**, cliquez sur **Alice**, puis sur **Tester l’injection**. Le résultat passe d’une ligne à zéro. La requête affichée garde le même `?`.

**Télécharger** enregistre un programme `.titus` avec les valeurs choisies. La page effectue les opérations en JavaScript et WebAssembly sur votre appareil. Elle illustre trois programmes prédéfinis. L’interpréteur local accepte vos propres fichiers.

## 2. Installation sur Mac ou Linux

Ouvrez le Terminal dans le dossier décompressé qui contient `pyproject.toml`. Sur Mac, tapez `cd `, faites glisser le dossier dans le Terminal et validez.

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
titus --version
titus examples/sign.titus
```

Il faut Python 3.11 ou plus récent. Si le Mac utilise une version plus ancienne, installez une version récente de Python puis recréez l’environnement. Après avoir rouvert le Terminal, revenez dans le dossier et lancez `source .venv/bin/activate`. Pour développer avec les modifications immédiatement visibles, utilisez `python -m pip install -e ".[dev]"`.

La démo de signature affiche ce résultat.

```text
Original order accepted:
True
Modified order accepted:
False
Private key: <secret>
```

La signature est créée sur les octets exacts du premier message. Remplacez un chiffre, un accent ou un espace dans le second et la vérification doit échouer.

### Commandes à garder sous la main

| Objectif | Commande depuis la racine |
|---|---|
| Interpréter le programme | `titus examples/shop.titus` |
| Utiliser le lanceur du dossier source | `python3 titus.py examples/sign.titus` |
| Vérifier le sous-ensemble compilable | `titus check examples/shop.titus` |
| Compiler et conserver le code C | `titus build examples/shop.titus` |
| Choisir le nom de sortie | `titusc examples/math.titus -o calcul` |
| Exécuter ce binaire | `./calcul` |
| Tester les exemples interprétés | `python tools/canary.py` |
| Tester les deux moteurs | `python tools/canary.py --native` |

## 3. Écrire son premier programme

Créez un fichier UTF-8 nommé `bonjour.titus`. Utilisez des espaces pour l’indentation. Deux espaces par niveau suffisent. Le signe `#` introduit un commentaire.

```titus
function bienvenue(nom)
  return "Bonjour {nom}"

noms = ["Alice", "Zoé", "東京"]
for each nom in noms
  print bienvenue(nom)
```

Lancez `titus bonjour.titus`. Chaque nom apparaît sur une ligne. Pour exécuter le même programme sans Python sur une machine compatible, lancez `titusc bonjour.titus` puis `./bonjour`.

| À écrire | Effet |
|---|---|
| `prix = 12` | Affecter une valeur |
| `prix == 12` | Tester l’égalité |
| `if prix > 10` puis `else` | Choisir le bloc à exécuter |
| `for each i in range(0, 3)` | Utiliser successivement 0, 1, 2 |
| `noms[0]` | Lire le premier élément |
| `append(noms, "Leo")` | Ajouter une valeur dans la liste |
| `len(noms)`, `sum([2, 4])` | Compter les éléments, additionner des nombres |
| `"Nom = {nom}"` | Insérer la valeur dans un texte |
| `"{{nom}}"`, `"Il dit ""oui"""` | Afficher des accolades ou des guillemets |
| `and`, `or`, `not` | Combiner des conditions |

Les noms de variables utilisent les lettres ASCII, les chiffres et le caractère `_`. Le premier caractère doit être une lettre ou `_`. Les chaînes de texte acceptent les caractères Unicode. Une interpolation contient un nom ou un chemin de champs. Pour afficher un calcul, stockez d’abord son résultat dans une variable.

### Types et enregistrements

```titus
type Produit
  nom: text
  quantite: number
  actif: bool

article = Produit("Café", 2, true)
if article.actif
  article.quantite = article.quantite + 3
  print "{article.nom} × {article.quantite}"
```

Le résultat est `Café × 5`. Les champs suivent l’ordre de déclaration. Un type peut référencer un type déjà déclaré, comme dans `examples/users.titus`. Deux variables qui désignent le même enregistrement ou la même liste voient les mêmes modifications.

## 4. Écrire une recherche SQLite paramétrée

```titus
allow database ":memory:"
db = database(":memory:")

db sql
  CREATE TABLE clients (nom TEXT NOT NULL, age INTEGER NOT NULL)
db sql
  INSERT INTO clients VALUES ('Alice', 34), ('Bob', 15)

minimum = 18
adultes = db sql
  SELECT nom, age FROM clients WHERE age >= {minimum}

for each personne in adultes
  print "{personne.nom} a {personne.age} ans"
```

SQLite reçoit une requête avec le marqueur `?` et la valeur `18` séparément. Le résultat est `Alice a 34 ans`. Pour un nom contenant une apostrophe, utilisez aussi `WHERE nom = {nomRecherche}`. Laissez les accolades hors des guillemets SQL. La valeur fournie reste une donnée. Les noms des tables et colonnes font partie du programme.

Le compilateur prépare un schéma temporaire avec les déclarations `CREATE TABLE` et vérifie les noms de colonnes. Si la structure réelle des résultats change, le binaire peut s’arrêter à l’exécution. Les résultats natifs acceptent jusqu’à 64 colonnes simples `TEXT`, `INTEGER` ou `INT` avec des noms distincts. Un résultat `NULL` provoque une erreur. Les valeurs entières sont transmises comme entiers. Les fractions de l’interpréteur sont converties en nombres flottants pour SQLite.

### Conserver les lignes sur disque

Remplacez `":memory:"` aux deux endroits par un nom comme `"clients.db"` et utilisez `CREATE TABLE IF NOT EXISTS` pour rouvrir une table existante. Les requêtes d’insertion seront rejouées à chaque exécution. Prévoyez une contrainte d’unicité si nécessaire. Chaque instruction réussie est validée séparément. Les blocs SQL acceptent une seule instruction de type `CREATE TABLE`, `DROP TABLE`, `SELECT`, `INSERT`, `UPDATE` ou `DELETE`. Les exemples livrés utilisent des bases en mémoire.

**Portée du contrôle.** La liaison des valeurs réduit le risque d’injection SQL à cet endroit. La logique de la requête et les droits des utilisateurs restent à définir dans l’application. Un programme qui demande de supprimer une table autorisée peut la supprimer.

## 5. Signer et vérifier avec ML-DSA-65

```titus
identite = signing_keys()
ordre = "Payer 10 euros à Alice"
preuve = sign(ordre, identite.private)
print verify(ordre, preuve, identite.public)
print verify("Payer 1000 euros à Alice", preuve, identite.public)
print identite.private
```

La clé publique et la signature sont des chaînes hexadécimales partageables. L’objet privé reste opaque dans TITUS. La signature vérifie le contenu avec la clé fournie. Pour savoir qui l’a signé, il faut avoir validé l’identité associée à cette clé. Pour une opération financière réelle, il faudrait également gérer l’autorisation, la date d’expiration et les rejouements.

## 6. Chiffrer et déchiffrer un message

```titus
destinataire = encryption_keys()
message = "Rendez-vous à 18 h"
enveloppe = encrypt(message, destinataire.public)
print decrypt(enveloppe, destinataire.private)
```

ML-KEM-768 établit un secret partagé. HKDF-SHA-256 en dérive une clé de 256 bits. AES-256-GCM protège le contenu et vérifie son intégrité. La chaîne retournée commence par `titus1.`. Une mauvaise clé ou une enveloppe modifiée provoque `decryption failed`. Les clés de chiffrement et de signature ont des usages distincts. Le chiffrement seul ne prouve pas l’identité de l’expéditeur.

### Réunir les trois opérations dans une commande

Lancez `titus examples/orders.titus`. Le programme chiffre une commande fictive, signe l’enveloppe chiffrée, puis enregistre l’enveloppe et la signature dans SQLite avec des paramètres. Il relit la ligne 42 et vérifie la signature avant de déchiffrer. La dernière vérification simule la modification de l’enveloppe.

```text
Order 42 / 2 notebooks
Modified envelope accepted:
False
```

Ce scénario concentre les trois fonctions principales de TITUS dans un fichier. Le numéro de commande reste lisible par SQLite. La protection des autres métadonnées et la conservation des identités dépendent de l’application.

## 7. Retrouver ses clés après fermeture

Chaque exécution de `signing_keys()` ou `encryption_keys()` crée une nouvelle paire. Les exemples suivants permettent de retrouver les deux paires dans un processus différent. Utilisez un dossier d’essai privé.

```bash
essai="$(mktemp -d)"
cp examples/save.titus examples/load.titus "$essai/"
export TITUS_KEY_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(32))')"
titus "$essai/save.titus"
titus "$essai/load.titus"
```

Le premier programme crée `identity.pem` et `recipient.pem` à côté de la source. Le second doit afficher `True`. Une seconde tentative d’écriture au même endroit est refusée. Si vous avez OpenSSL 3.5+ et le compilateur, lancez aussi `titusc "$essai/load.titus"` puis `"$essai/load"` dans le même Terminal.

| Fonction | Rôle |
|---|---|
| `allow key "identity.pem"` | Autoriser exactement ce fichier local |
| `save_key("identity.pem", identite.private)` | Créer un nouveau fichier PKCS#8 chiffré |
| `load_signing_keys("identity.pem")` | Recharger une paire ML-DSA-65 |
| `load_encryption_keys("recipient.pem")` | Recharger une paire ML-KEM-768 |

**Le secret d’essai disparaît à la fermeture du Terminal.** Pour conserver des clés réelles entre sessions, créez un secret aléatoire de 32 octets dans un gestionnaire de secrets, injectez sa représentation hexadécimale minuscule de 64 caractères à chaque lancement et sauvegardez les fichiers chiffrés séparément. Une valeur courte ou un mot de passe humain ne convient pas. La perte du secret rend les fichiers inaccessibles. Évitez les clés réelles pendant cette phase expérimentale.

Les fichiers sont créés avec des droits au plus égaux à `0600`. La lecture refuse les fichiers accessibles au groupe ou aux autres comptes, les liens, le mauvais propriétaire et le mauvais type de clé. Protégez aussi le répertoire. Utilisez `unset TITUS_KEY_PASSWORD` à la fin de l’essai. Les fichiers chiffrés restent dans le dossier temporaire.

## 8. Compiler sur macOS ou Linux

Le compilateur produit un fichier C puis un exécutable. Les chemins des bases et des clés sont résolus depuis le dossier de la source au moment de la compilation. Après un déplacement, recompilez sur la machine cible. Le binaire dépend des bibliothèques liées sur cette machine.

Sur Mac, installez les outils de développement d’Apple si `cc --version` échoue. Avec Homebrew, indiquez explicitement le chemin d’OpenSSL pour éviter une autre bibliothèque système.

```bash
brew install openssl@3 sqlite
export CPPFLAGS="-I$(brew --prefix openssl@3)/include -I$(brew --prefix sqlite)/include"
export LDFLAGS="-L$(brew --prefix openssl@3)/lib -L$(brew --prefix sqlite)/lib"
"$(brew --prefix openssl@3)/bin/openssl" version
titusc examples/sign.titus
./examples/sign
```

Sur Debian 13, les paquets utiles sont `build-essential`, `libsqlite3-dev` et `libssl-dev`. Vérifiez la version avec `openssl version`. Les opérations post-quantiques natives nécessitent OpenSSL 3.5 ou supérieur avec les algorithmes activés. Si le système reste en 3.0, les exemples non cryptographiques restent compilables. Le paquet Python peut utiliser sa propre version d’OpenSSL.

## 9. Quel moteur choisir ?

| Fonction | Interpréteur | Compilateur |
|---|---|---|
| Entiers, conditions, boucles, listes, types | Oui | Oui, types fixes et listes homogènes |
| Décimaux, division, `number` | Oui | Non |
| Fonctions reçues en argument | Oui | Appels directs uniquement |
| `try/catch`, `read_lines` et `allow read` | Oui | Non |
| `secret`, `sum` et interpolation | Oui | Oui, nombres entiers pour `sum` |
| SQL paramétré | Oui | Oui, contrôle du schéma et des colonnes |
| Signatures, chiffrement et clés persistantes | Oui | Oui avec OpenSSL 3.5+ et POSIX pour les fichiers |

Pour une fonction compilable, passez les données en paramètres, terminez par `return` et appelez-la au moins une fois dans la source. Le compilateur spécialise les fonctions selon leurs appels. L’interpréteur convient aux essais dynamiques. Un exemple avec gestion des erreurs suit.

```titus
try
  lignes = read_lines("absent.txt")
catch erreur
  print "Lecture interrompue — {erreur}"
```

Le programme intercepte le refus de lecture. Pour autoriser un fichier précis, placez `allow read "notes.txt"` au premier niveau puis utilisez `read_lines("notes.txt")`. Les permissions sont écrites dans le programme lui-même. Examinez la source entière avant de lancer un fichier reçu d’un tiers.

## 10. Diagnostic rapide

| Message ou symptôme | Vérification |
|---|---|
| `titus: command not found` | Réactivez `.venv` puis lancez `python -m titus --version`. |
| Module `cryptography` absent | Vérifiez l’environnement avec `python -m pip show cryptography` et réinstallez le projet. |
| `permission denied` | Comparez le nom, le type d’autorisation et le dossier de la source. |
| `cannot load encrypted key` | Vérifiez le secret, le fichier, le propriétaire, les droits et la famille de clé. |
| `key file already exists` | Conservez l’ancienne clé. Utilisez un autre nom pour une nouvelle identité. |
| `SQL result schema changed` | Comparez la structure de la base réelle aux colonnes attendues par la source. |
| `C build failed` | Vérifiez `cc`, les en-têtes et les options de liaison. |
| Résultat local différent de l’exécutable | Vérifiez la version installée, les chemins intégrés et la date de recompilation. |

Pour rapporter un problème, fournissez la version, le moteur, le système et un exemple minimal avec des données fictives. Les contrôles disponibles sont décrits dans [le rapport de validation](VALIDATION.md).
