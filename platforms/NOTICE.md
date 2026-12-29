# Distribution de TITUS 0.10.1

Conserver `bin` à côté de `lib` et les mentions de licence avec chaque paquet. Les profils et tests diffèrent par plateforme. Les images du runtime sont exécutables et doivent provenir d’une source de confiance. Pour les essais, choisir des données fictives et des clés temporaires.

| Cible | Contenu et dépendances | Vérification initiale avant intégration |
| --- | --- | --- |
| `linux-x86_64` | SQLite, OpenSSL, zlib et Zstandard liés statiquement dans l’image. Chargeur, libc et libm du système. Symboles glibc jusqu’à 2.38. | Construction, exécution et reconstruction sur Debian 13 x86-64 |
| `linux-arm64` | SQLite, OpenSSL, zlib et Zstandard intégrés. Chargeur, glibc et libm de la cible. Construction pour Debian 13. | Construction et reconstruction sur matériel ARM64 sous Debian 13 |
| `macos-arm64` et `macos-x86_64` | Préversions avec SQLite système, CommonCrypto et zlib. Amorçage à partir de `seed.c`. | Compilation croisée et inspection des formats, sans essai sur Mac |
| `windows-x86_64` | Préversion qui utilise `winsqlite3.dll` et BCrypt du système. Amorçage à partir de `seed.c`. | Compilation croisée et inspection du format PE, sans essai sous Windows |

Les deux familles de préversions de bureau acceptent les bases en mémoire uniquement. Signature, chiffrement, opérations de clés et fichiers Base64 de la chaîne Linux y sont indisponibles. La démo utilise des réservations de stock sans signature. Windows ne propose ni compression zlib, ni modules locaux du profil POSIX, ni `parallel`. Les paquets de bureau ne fournissent pas la construction auxiliaire `--target c11`. Les fichiers macOS ne sont pas notarisés. Il faut une signature adéquate pour les sorties Mach-O produites sur Linux. La liaison locale sur Mac appelle l’outil système de signature ad hoc. Respecter les contrôles du système. Les programmes de développement ne constituent pas une publication certifiée.

Le format direct réserve 2 Mio au code et aux littéraux par programme. Le fichier `.kit` contient le runtime et les services de la cible. La commande `build` en a besoin, le programme compilé l’incorpore. La chaîne Linux x86-64 fournit toutes les images pour compiler vers les cinq cibles. Les autres dossiers contiennent uniquement leur propre image. L’exécution d’un programme compilé nécessite toujours les bibliothèques système mentionnées.

## Composants

TITUS est sous [licence MIT](../LICENSE). Les modèles de conversion Python et Rust se trouvent dans `selfhost/templates` de l’archive source, avec leur licence et leurs manifestes. Pour utiliser `--project` avec ces destinations, copiez ce dossier vers `platforms/<cible>/lib/titus/ports`. Les cinq archives natives fonctionnent sans cet ajout. Les notices fournies couvrent [OpenSSL](licenses/libssl3t64.txt), [OpenSSL ARM64](licenses/arm64-openssl.txt), [Apache 2.0](licenses/Apache-2.0.txt), [SQLite](licenses/libsqlite3-0.txt), [zlib](licenses/zlib1g.txt), [Zstandard](licenses/libzstd1.txt) et [Zig](licenses/Zig.txt). La construction x86-64 utilise directement le code C de [SQLite 3.55.0](https://sqlite.org/releaselog/3_55_0.html), avec contrôle des empreintes SHA3-256. La cible ARM64 utilise la bibliothèque SQLite de Debian 13. Les bibliothèques système macOS et Windows restent fournies par les systèmes respectifs. Le SDK et le compilateur Zig ne sont pas distribués dans ce paquet.

## Vérifier TITUS 0.10.1 sur le système cible

Pour macOS, `sh selfhost/tests/desktop.sh` depuis la racine compare la démo, l’interpréteur, l’exécutable produit et une conversion de catalogue. Pour Windows x64, `.\selfhost\tests\desktop.ps1` vérifie la version, les diagnostics, la démo et l’application native. Les [essais sur les cinq systèmes](https://github.com/ddemangel/TITUS/blob/v0.10.0/docs/VALIDATION.md) ont vérifié le parcours de stock sur chaque cible. Le contrôle Linux du script shell ne certifie pas macOS. Les scripts ne modifient pas les réglages de sécurité de l’hôte.

Les commandes de lots cryptographiques exigent le profil OpenSSL de Linux. Les services HTTP locaux nécessitent POSIX. Le contrôle du code rejette la génération vers une préversion qui ne possède pas une primitive requise. `titus spec --json` décrit le profil Linux de référence dans toutes les archives. Sur une préversion de bureau, les restrictions de cette notice s’appliquent en plus.
