# Cinq programmes à copier et à modifier

**Un client clique trois fois. Faut-il expédier trois colis ?** Ouvrez [la boutique](../TITUS-Boutique.html) depuis l’archive décompressée. Cliquez sur **Signer et commander**, puis **Renvoyer deux fois**. Il reste 8 carnets et une seule vente de 13 €. **Modifier la quantité** montre le refus d’une modification après signature. Dépliez le programme exécuté pour le copier dans [Studio](../titus/studio.html).

Le navigateur rejoue la séquence choisie en mémoire. Chaque essai utilise une base et une clé éphémères. La démonstration HTTP décrite plus bas utilise une base sur disque. Ces deux exercices utilisent des données fictives et ne traitent aucun paiement.

## Vérifier une commande sans installer de compilateur

Avec l’installation Python, cette commande compare la sortie de l’exemple 4 avec un reçu connu sur quatre parcours.

```bash
titus verify examples/quickstart/04_orders_with_signature.titus --expect examples/quickstart/04_orders_with_signature.txt --engines bytecode python roundtrip
```

L’exemple contrôle aussi le nombre de ventes avec `ensure`. [Refaire le test avec les deux moteurs natifs et Rust](../docs/PORTABILITE_FR.md#vérifier-une-vente).

## Choisir un exemple

Depuis la racine du projet, utilisez `python3 install.py` puis `source .venv/bin/activate` sur Mac ou Linux. Le premier lancement peut télécharger des dépendances. Dans la distribution Linux autonome, remplacez `titus` par `./titus`.

| Programme | Sources à comparer | Résultat et vérification |
|---|---|---|
| 1. Signer une autorisation | [TITUS](quickstart/01_sign_message.titus) · [Python](quickstart/01_sign_message.py) · [Rust](quickstart/01_sign_message.rs) | `True`, `False`. La signature de deux carnets ne valide pas vingt carnets. |
| 2. Chiffrer une note | [TITUS](quickstart/02_encrypt_note.titus) · [Python](quickstart/02_encrypt_note.py) · [Rust](quickstart/02_encrypt_note.rs) | `True`. La clé publique sert à chiffrer. La clé privée du destinataire ouvre l’enveloppe. |
| 3. Chercher un produit | [TITUS](quickstart/03_simple_shop.titus) · [Python](quickstart/03_simple_shop.py) · [Rust](quickstart/03_simple_shop.rs) | `Carnet d'été`, `650`. L’apostrophe fait partie de la valeur liée à la requête SQLite. Le prix est exprimé en centimes. |
| 4. Enregistrer une commande signée | [TITUS](quickstart/04_orders_with_signature.titus) · [Python](quickstart/04_orders_with_signature.py) · [Rust](quickstart/04_orders_with_signature.rs) | `applied` puis deux `replay`. La fin affiche 8 articles restants, une ligne de commande et 1 300 centimes. |
| 5. Contrôler un journal | [TITUS](quickstart/05_admin_report.titus) · [Python](quickstart/05_admin_report.py) · [Rust](quickstart/05_admin_report.rs) | `True`, `False`. Le rapport lie nom, version et empreinte SHA-256 du [journal](quickstart/events.txt). Une modification du rapport invalide la signature. |

```bash
titus examples/quickstart/01_sign_message.titus
titus examples/quickstart/02_encrypt_note.titus
titus examples/quickstart/03_simple_shop.titus
titus examples/quickstart/04_orders_with_signature.titus
titus examples/quickstart/05_admin_report.titus
```

Pour une première modification, remplacez `quantity = 2` par `quantity = 3` dans le programme 4. Le total attendu passe à 1 950 centimes et le stock à 7. Avec une quantité de 11, la réservation échoue trois fois. Le stock reste à 10 et les deux derniers compteurs restent à zéro.

Les fichiers Python et Rust sont produits par `titus convert`. Les programmes Python s’exécutent directement dans l’environnement installé. Pour Rust, générez un projet qui inclut la bibliothèque d’appui. Par exemple, pour le rapport, copiez aussi le journal fictif. Le convertisseur ne transporte aucune donnée.

```bash
python examples/quickstart/05_admin_report.py
titus convert examples/quickstart/05_admin_report.py --to rust --project rapport-rs
cp examples/quickstart/events.txt rapport-rs/
(cd rapport-rs && cargo run --release --locked)
```

Les clés des cinq programmes restent en mémoire. Pour vérifier le travail d’une autre personne, il faut obtenir sa clé publique par une voie de confiance. Pour essayer une signature de fichier séparée avec sauvegarde de la clé chiffrée, lancez `titus demo sign`. Pour vérifier un export CSV modifié, lancez `titus demo audit`.

## Boutique HTTP sur la machine locale

```bash
titus demo shop
titus demo shop --source
```

La démonstration utilise un répertoire temporaire, un mot de passe aléatoire et un port libre sur `127.0.0.1`. Le [serveur](../titus/apps/shop/server.titus) lit le catalogue et les prix en base. Il vérifie la signature avec la clé publique du client. L’opération `once` associe la réservation de stock, la création de la commande et son reçu dans une seule transaction. Une modification du texte signé produit une erreur HTTP 403. Une nouvelle signature valide sur une quantité différente avec le même identifiant produit une erreur 409.

Pour conserver la base sur disque, exécutez les commandes suivantes dans un terminal Mac ou Linux avec l’environnement activé. Le mot de passe de démonstration vit dans ce terminal. Si vous le fermez, utilisez un nouveau dossier pour un autre essai. N’utilisez aucune vraie clé.

```bash
titus new shop papeterie
export TITUS_KEY_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(32))')"
titus papeterie/setup.titus
```

Ouvrez un **second terminal** dans le même dépôt. Le serveur lit uniquement la clé publique de démonstration. Gardez-le ouvert pendant le test.

```bash
source .venv/bin/activate
titus papeterie/server.titus
```

Dans le **premier terminal**, lancez le [client](../titus/apps/shop/client.titus) deux fois.

```bash
titus papeterie/client.titus
titus papeterie/client.titus
unset TITUS_KEY_PASSWORD
```

Au second lancement, les trois envois valides affichent `replay` et il reste 8 carnets. Les deux erreurs HTTP affichées à chaque passage font partie du test. Arrêtez le serveur avec Ctrl+C. La base `papeterie/shop.db` contient une seule commande. Le [programme d’initialisation](../titus/apps/shop/setup.titus) refuse d’écraser la clé privée existante.

**Ce que couvre la protection.** Le client doit renvoyer le même identifiant, espaces compris. La transaction porte sur une base SQLite. Une passerelle de paiement, la livraison et l’envoi de courriels demandent leurs propres mécanismes de confirmation. Le serveur illustre un seul acheteur préenregistré sur la boucle locale. Il n’est pas destiné à une exposition Internet.

[Portabilité et limites](../docs/PORTABILITE_FR.md) · [Guide TITUS](../docs/GUIDE_FR.md) · [Les autres applications](../docs/ATELIER_FR.md)
