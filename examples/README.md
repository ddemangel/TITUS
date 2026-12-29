# Cinq recettes TITUS

Lancez les commandes depuis la racine du projet après avoir mis le dossier `bin` de la distribution Linux dans votre `PATH`. Le dossier `quickstart` contient les cinq sources TITUS. Le dépôt et l’archive source ajoutent leurs conversions de référence.

| Programme à exécuter avec `titus run` | À essayer |
| --- | --- |
| [examples/quickstart/01_sign_message.titus](quickstart/01_sign_message.titus) | Vérifier le message et sa variante avec la même signature. |
| [examples/quickstart/02_encrypt_note.titus](quickstart/02_encrypt_note.titus) | Chiffrer une note avec une clé publique puis la relire avec la clé privée. |
| [examples/quickstart/03_simple_shop.titus](quickstart/03_simple_shop.titus) | Relire le prix d’un produit dont le nom contient une apostrophe. |
| [examples/quickstart/04_orders_with_signature.titus](quickstart/04_orders_with_signature.titus) | Rejouer une commande et contrôler le stock final. |
| [examples/quickstart/05_admin_report.titus](quickstart/05_admin_report.titus) | Lire le journal fourni et vérifier un rapport signé. |

```sh
titus run examples/quickstart/01_sign_message.titus
titus run examples/quickstart/02_encrypt_note.titus
titus run examples/quickstart/03_simple_shop.titus
titus run examples/quickstart/04_orders_with_signature.titus
titus run examples/quickstart/05_admin_report.titus
```

Pour une signature de fichier, voir [le document et les programmes associés](../titus/apps/sign/). Les démonstrations à clés persistantes exigent `TITUS_KEY_PASSWORD` et un répertoire privé. Utilisez des données jetables.

## Convertir un exemple

```sh
titus convert examples/quickstart/01_sign_message.titus --to python -o essai.py
titus convert essai.py --to rust -o essai.rs
titus convert essai.rs --to titus
```

Depuis une archive native, copiez d’abord `selfhost/templates` de l’archive source de même version vers `platforms/<cible>/lib/titus/ports` pour activer la création de projets Python et Rust autonomes. La conversion de fichiers ci-dessus fonctionne sans cet ajout.

Le convertisseur accepte les six directions entre les trois syntaxes du sous-ensemble commun. `--project NOUVEAU_DOSSIER` inclut les modèles de support pour la destination. L’import de projets arbitraires et les dépendances externes propres à un projet dépassent ce périmètre.
