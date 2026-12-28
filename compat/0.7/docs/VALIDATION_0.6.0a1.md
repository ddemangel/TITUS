# Vérification locale de TITUS 0.6.0a1

27 décembre 2026 · Alpha · Linux x86-64, Debian 13, GCC 14.2, OpenSSL 3.5.10, cryptography 50.0.0, Rust 1.101.0 et Chromium 158.

Cette version reprend [0.5.0a1](VALIDATION_0.5.0a1.md). La référence historique du dépôt est [8b6ffe2](https://github.com/ddemangel/TITUS/commit/8b6ffe2a7565de72db1b5316031ff508e31a8697). Les dix exemples d’origine et les tests antérieurs sont conservés. Les contrôles portent sur ce corpus et sur les nouveaux cas décrits ici.

## Résultats

| Contrôle | Observation |
|---|---|
| Suite Python | 189 tests existants et 11 nouveaux, soit 200 contrôles avec le fournisseur optionnel RustCrypto. Son test d’interopérabilité est ignoré si ce fournisseur est absent. |
| Compilateur | Les deux passes en TITUS ont produit deux traductions C11 successives identiques. Dix autres programmes ont généré le même C11 avec le noyau hébergé et compilé. |
| Programmes historiques | 10 programmes interprétés, 10 en bytecode, 9 en C11 et 9 en assembleur direct. Les sorties de `titus demo all` correspondent aux 13 démonstrations du contrat initial. |
| Boutique | Une seule commande à 1 300 centimes après trois envois. Il reste 8 carnets. Un message modifié est refusé avec HTTP 403. Un changement signé sous le même identifiant reçoit HTTP 409. La quantité 11 dans l’exemple 4 laisse le stock de 10 intact. |
| Convertisseur | 5 exemples × 6 directions. Les sources Python générées et les projets Cargo compilés en mode release rendent les mêmes sorties que TITUS. Les deux tests unitaires Rust contrôlent le cas de réservation et le traitement des messages. |
| Interopérabilité | Signatures produites en Rust puis vérifiées en Python et réciproquement. Enveloppe produite en Rust puis déchiffrée avec PyCA. Les cinq exemples passent dans l’interpréteur et en bytecode. Les quatre premiers passent aussi en C11 et en direct. La lecture de fichier du cinquième requiert un moteur dynamique en TITUS. |
| Reprise sur SQLite | Avec 24 processus et un seul identifiant, une application et 23 relances. Avec deux identifiants en concurrence, une application, 11 relances et 12 rejets. Après un arrêt brutal en cours d’écriture, le stock de départ et l’absence de reçu ont été vérifiés avant une nouvelle tentative réussie. |
| Cache SQL | Contrôle des paramètres UTF-8 et d’une apostrophe, de deux connexions et d’un dépassement des 32 emplacements. Trois cycles de 1 000 insertions avec contrôle des requêtes ouvertes, des valeurs effacées et du retour de la mémoire comptabilisée par SQLite à sa valeur initiale. |
| Navigateur | Boutique hors ligne en 1 340 et 375 pixels. Résultat identique au programme copié dans la CLI, relances, modification, réinitialisation et second produit. Les trois programmes d’ouverture du README ont donné les mêmes résultats dans Studio et la CLI. Les tests de la démo guidée et de Studio restent actifs. Aucun appel HTTP externe observé. |

Les tests ASan et UBSan couvrent le C produit et le runtime compilé avec instrumentation. La détection générale des fuites a été désactivée car LeakSanitizer ne pouvait pas s’exécuter dans l’environnement de validation. Le contrôle des compteurs SQLite est spécifique à cette bibliothèque. L’assembleur généré, le pilote du noyau et la bibliothèque Rust précompilée restent hors de cette instrumentation.

## Reproduire sur Linux

Utiliser Python 3.11+, les outils C et C++17, SQLite, OpenSSL 3.5+, zlib et une version récente de Rust avec Cargo. Les commandes suivantes partent du dépôt source et de son environnement installé.

```bash
cargo build --release --locked --manifest-path provider/Cargo.toml --target-dir build/rustcrypto
export TITUS_RUSTCRYPTO_LIB="$PWD/build/rustcrypto/release/libtitus_provider.a"
python -W error::ResourceWarning -m unittest discover -s tests -v
python tools/build_core.py -o titus-core
TITUS_NATIVE_CORE="$PWD/titus-core" python -m unittest discover -s tests -v
python tools/check_sql_cache.py
python tools/canary.py --native --direct --bytecode
python tools/once_canary.py --direct --bytecode
python tools/contract.py
cargo test --release --locked --manifest-path titus/port/Cargo.toml
python tools/check_conversion.py
titus demo shop
```

Pour le navigateur, installer les dépendances facultatives, puis tester les pages locales.

```bash
python -m pip install ".[browser]"
python -m playwright install chromium
python tools/browser_canary.py --native --page TITUS-Demo.html
python tools/studio_canary.py
python tools/shop_canary.py
```

La configuration CI prévoit une vérification du convertisseur sous Linux, macOS et Windows. Seul Linux x86-64 a été exécuté ici. Les petits écrans sont simulés dans Chromium. Aucune exécution publique de GitHub Actions et aucun audit indépendant ne sont attestés. Le noyau en TITUS utilise encore Python pour le pilotage, le typage, la préparation SQL et la génération directe. Voir la [feuille de route](ROADMAP_FR.md) et les [limites de la portabilité](PORTABILITE_FR.md).
