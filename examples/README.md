# Cinq recettes TITUS

Lancez les commandes depuis la racine du projet après avoir mis le dossier `bin` de la distribution Linux dans votre `PATH`. Le dossier `quickstart` contient les cinq sources TITUS. Le convertisseur peut en exporter le sous-ensemble commun sur demande.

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

Pour une signature de fichier, voir [le document et les programmes associés](../titus/apps/sign/). Les démonstrations à clés persistantes exigent un mot de passe de clé protégé et un répertoire privé. Utilisez des données jetables.
