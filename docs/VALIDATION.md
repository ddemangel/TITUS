# TITUS 0.2.0 • Rapport de validation locale

**26 décembre 2026** · Linux x86-64, Debian 13 · GCC 14.2.0 · OpenSSL système 3.5.10

## Résultats

Chaque ligne indique un passage distinct. Les mêmes 69 tests sont rejoués dans plusieurs configurations. Les chiffres ne s’additionnent pas pour obtenir un nombre de tests différents.

| Contrôle | Résultat observé |
|---|---|
| Python 3.12.16 avec cryptography 50.0.0 | 69 tests réussis, aucune omission |
| Python 3.13.5 avec cryptography 51.0.1 | 69 tests réussis, aucune omission |
| GCC avec AddressSanitizer et UndefinedBehaviorSanitizer | 69 tests réussis, détection des fuites désactivée localement |
| Exemples en processus séparés | 10 interprétés et 9 compilés réussis |
| Documentation | Les 12 blocs TITUS des deux manuels et du README ont été exécutés |
| Démo en français et anglais | Chromium 158, formats 1440 × 940 et 375 × 812, trois scénarios et aucune requête HTTP observée depuis la page |
| Exports de la démo | 5 téléchargements par format, relus, compilés et exécutés. Comparaison des résultats déterministes et des textes déchiffrés |
| Paquets Python | Wheel et archive source validés avec Twine, installation en environnements vierges et commandes testées hors du dépôt |
| Fichiers GitHub | Quatre workflows soumis à actionlint 1.7.12. Exécution hébergée à confirmer après publication du dépôt |
| Style Python | Contrôle Ruff et vérification du formatage |

Le programme `demo.titus` utilise `try/catch`. Il est donc réservé à l’interpréteur. Les neuf autres exemples passent dans les deux moteurs.

## Ce que les contrôles vérifient

- La signature valide passe. Le message modifié, une autre clé publique et une signature mal formée sont refusés.
- Les deux moteurs savent relire les clés chiffrées créées par l’autre. Ils échangent des signatures et des enveloppes dans les deux sens, y compris pour un message multilingue.
- Un mauvais destinataire, un contenu modifié, une famille de clés incorrecte, un mauvais secret de fichier ou un lien symbolique entraînent un échec. La sauvegarde refuse d’écraser un fichier existant.
- Le programme SQL rejoue la recherche fournie. Une recherche normale retrouve Alice. La saisie ressemblant à une condition SQL ne renvoie aucune ligne. Les tests couvrent les apostrophes, les grands entiers, les paramètres incorrects, les colonnes inconnues et certaines différences de schéma.
- Les parcours de listes, alias, enregistrements, récursion, débordements, permissions, erreurs et court-circuit logique ont des contrôles dédiés.
- Le scénario `orders.titus` teste ensemble signature, chiffrement et SQLite. La vérification a lieu avant la lecture du contenu.

## Point de départ et limites

Le projet fourni comportait 7 tests d’interpréteur et 30 exécutions de tests du compilateur, dont des cas répétés par héritage. Lors de la première exécution, 11 résultats ont échoué car LeakSanitizer ne pouvait pas démarrer sous le mécanisme de traçage de l’environnement local. En laissant ASan et UBSan actifs et en désactivant la seule détection des fuites, les 30 exécutions initiales ont réussi. Les cas communs ont ensuite été regroupés dans la suite TITUS.

La version native vérifie également à la sortie normale que son compteur d’objets TITUS est revenu à zéro. Ce compteur ne couvre pas toutes les allocations des bibliothèques. LeakSanitizer reste activé dans le workflow natif GitHub pour un contrôle sur un autre système.

Les tests locaux ne valident pas macOS, Safari, un appareil physique, Windows, les versions Python supplémentaires de la matrice hébergée, un déploiement GitHub Pages ou la publication sur PyPI. Aucun audit de sécurité externe ou certificat de conformité n’est fourni. Le format d’enveloppe TITUS est expérimental.

## Reproduire

Après l’installation des bibliothèques de développement SQLite et OpenSSL 3.5+, depuis la racine du dépôt, utilisez les commandes suivantes.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,browser]"
make lint
make test
make native
make sanitize
python -m playwright install chromium
make browser
python tools/browser_canary.py --native
make package
python tools/check_package.py --native
```

`make browser` demande aussi Node.js 22+ et npm. `make sanitize` conserve le réglage de détection des fuites du système. La reproduction exacte du passage local limité s’obtient avec `ASAN_OPTIONS=detect_leaks=0 make sanitize`. Réservez ce réglage aux environnements où LeakSanitizer ne peut pas fonctionner.
