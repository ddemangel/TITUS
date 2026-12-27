# Validation de TITUS 0.3.0a4

27 décembre 2026 · Préversion expérimentale · Debian 13, Linux x86-64, GCC 14.2.0, OpenSSL 3.5.10, cryptography 50.0.0.

La référence de départ est le commit 8b6ffe2a7565de72db1b5316031ff508e31a8697 de ddemangel/TITUS. Les 68 fichiers de la référence ont été vérifiés avec les identifiants de leur contenu Git. Le dernier correctif de libération du tampon natif est conservé. Le paquet et la commande affichent 0.3.0a4. Les déclencheurs de publication du dépôt de référence sont conservés. Les pages HTML historiques gardent leurs versions d’origine.

| Vérification locale | Observation |
|---|---|
| Référence avant intégration | 69 tests validés, 10 exemples interprétés et 9 compilés |
| Suite intégrée, Python 3.12.16 | 151 réussites, 0 échec et 0 omission |
| Même suite, Python 3.13.5 | 151 réussites, 0 échec et 0 omission |
| Même suite avec ASan et UBSan | 151 réussites, détection des fuites désactivée |
| Comparaison avec la 0.3.0a3 | Douze démos inchangées. Sur un corpus de 51 entrées, 38 traductions C sont identiques octet par octet et 13 diagnostics sont identiques |
| Nouvelle voie directe | 9 exemples historiques compilés et exécutés. Sorties égales à l’interpréteur et au C11. `titus demo compiler` compare aussi une commande signée, chiffrée et stockée dans SQLite |
| Concurrence à trois | 8 interpréteurs, 8 exécutables C11 et 8 exécutables directs sur la même base. Une seule réservation, 23 répétitions. À deux identifiants, une réservation, 11 répétitions et 12 refus |
| Reprise à trois | Après interruption dans une transaction, reprise directe puis relance C11 et interprétée. Un seul reçu et une seule tâche, 30 crédits restants |
| Régression des exemples | Les programmes historiques, l’interpréteur, la grammaire, le paramétrage SQL et les cinq fichiers C historiques ne changent pas |
| Contrôle SQLite facultatif | Ordre inversé signalé avant toute écriture, anciennes commandes conservées, copie inchangée, plusieurs cibles refusées même avec des parenthèses |
| Démo schema | Sur des copies jetables, livraison à Paris avant correction, à Nice après correction. La déclaration à jour est acceptée |
| [Cinq incidents](CAS_REELS.md) | Même sortie pour les dix sources avant et après correction en CLI, C11 et Studio |
| 24 processus, une opération | 12 CLI et 12 natifs, 1 application et 23 doublons, 70 engagés et 30 restants |
| 24 processus, deux opérations | 1 application, 11 doublons et 12 refus, un seul travail dans la file |
| Arrêt forcé entre deux écritures | Après arrêt, 100 crédits, 0 tâche et 0 reçu. Reprise native puis relance interprétée, 30 crédits, 1 tâche et 1 reçu |
| Erreurs et compatibilité | Même identifiant avec coût modifié ou type différent refusé. Zéro ligne, plusieurs lignes et erreur de contrainte testés. Fonction existante appelée once sans bloc conservée |
| Exemples historiques après intégration | 10 interprétés et 9 natifs, demo.titus exige try/catch |
| Studio autonome sur Chromium 158 | 1 360 × 920 et 375 × 812, 5 incidents avec comparaisons des 10 programmes à la CLI, 9 programmes historiques par format dont la page vierge, 8 exports par format comparés à la CLI, aucune requête HTTP externe |
| Studio et CLI | Signature ML-DSA vérifiée dans les deux sens, message ML-KEM du navigateur déchiffré côté CLI, saisie libre, import, erreur, arrêt et reprise |
| Démo guidée historique | 1 440 × 940 et 375 × 812, 3 scénarios et 5 exports par format, tests natifs |
| Applications | Coffre comparé octet par octet, document et rapport modifiés détectés, SQLite persistante, serveur éphémère avec POST et deux GET |
| Réseau local | HTTPS avec certificat de test approuvé, rejet du certificat non approuvé, redirection refusée, taille contrôlée, chevauchement de deux requêtes vérifié par synchronisation |
| Extension VS Code | VSIX 0.3.1 construit et installé avec la CLI VS Code 1.151.1 dans un profil vierge, grammaire testée avec TextMate et Oniguruma, commandes vérifiées avec un hôte simulé |

Après une installation propre des dépendances verrouillées du navigateur, la reconstruction de Studio a produit exactement le fichier livré. Les essais Chromium ont aussi été exécutés sur cette reconstruction. La nouvelle inspection de fichier SQLite est réservée à la ligne de commande.

## Cibles du compilateur direct

| Cible | Essais effectués | Limites |
|---|---|---|
| Linux x86-64 | Exécution locale des tests, de la démo, des exemples et des contrôles de concurrence | Les contrôles ASan et UBSan instrumentent le C compilé, y compris les fonctions du runtime. Ils ne couvrent pas directement les instructions assembleur écrites par le générateur. |
| Linux ARM64 | 24 exécutions sous QEMU 10.0.13 comparées à l’interpréteur. Les bibliothèques cibles comprennent SQLite 3.46.1 et OpenSSL 3.5.9 | Aucun appareil ARM physique |
| macOS Apple Silicon et Intel | Pour chacune des deux architectures, assemblage de 27 fichiers objets Mach-O et édition de liens de 7 exécutables sans dépendance SQLite ou OpenSSL | Construction croisée sous Linux, sans exécution macOS. Liens SQLite et OpenSSL sur Mac à vérifier |

Le compilateur a produit l’assembleur. Pour les vérifications croisées, Zig 0.17.1 a fourni les outils d’assemblage et d’édition de liens. Ces outils et QEMU ne sont pas des dépendances de TITUS. Les 24 exécutions ARM64 regroupent les neuf exemples compilables, les dix variantes des cinq incidents, l’application de commande et quatre lancements couvrant la préparation et les deux variantes de l’exemple de migration.

Un essai séparé avec une graine fixe a généré 160 paires de calculs et de comparaisons, plus trois vérifications de texte et de spécialisation de fonctions. Les 323 résultats concordent entre l’interpréteur, les deux voies natives sur Linux x86-64 et la voie directe sous Linux ARM64 émulé. Ce cas supplémentaire a aussi été assemblé et lié pour les deux cibles Mac. Ces essais vérifient des résultats fonctionnels. Ils ne constituent ni une mesure de vitesse ni une preuve formelle.

Le contrôle de compatibilité C11 utilise le même répertoire de base pour les deux versions afin de conserver les chemins intégrés. Le corpus comprend les exemples, les applications, les blocs TITUS des guides et quatre cas sur les expressions. Le contrôle des diagnostics concerne les entrées hors du sous-ensemble natif. Le code du compilateur a été réorganisé pour partager le typage et les instructions intermédiaires.

Le contrôle des paquets a installé la wheel et l’archive source dans deux environnements vierges distincts, depuis un répertoire extérieur. Les deux installations ont lancé les douze démonstrations et la démo du compilateur, ouvert un projet copié, vérifié l’identité de Studio et compilé les programmes shop, sign, encrypt, orders et le cas budget. Le contrôle Twine en mode strict a validé les deux distributions. Les commandes en fin de page permettent de reproduire les contrôles.

Le test de concurrence utilise des fichiers SQLite locaux et des processus séparés. Une connexion de contrôle détient initialement un verrou afin de provoquer la contention. Le test d’arrêt déclenche une pause instrumentée après le débit dans l’interpréteur puis arrête brutalement ce processus. Il vérifie l’intégrité du fichier et le solde avant de rejouer le travail. Ces mesures ne couvrent pas de panne matérielle, de système distribué ou de service externe. Les sorties de `python tools/once_canary.py` et `titus demo cases` donnent le détail.

Un essai séparé a créé une base SQLite temporaire en version 0.2.0 avec chaque moteur. Une requête à paramètre texte contenant une apostrophe et des caractères japonais a donné le même résultat avec les trois modes de la 0.3.0a4 et laissé le fichier inchangé. Après une réservation par le binaire direct et deux répétitions par les autres moteurs, la version 0.2.0 a relu 8 unités sur 10. Ce contrôle concerne le schéma de test. Le nom de table `__titus_once_v1` est désormais réservé.

Les mêmes 151 tests ont été rejoués dans plusieurs configurations. Les 69 tests de la référence et les 36 ajouts de la première préversion sont conservés. Les 16 tests ajoutés en 0.3.0a2 couvrent les incidents et la cohérence des moteurs. Les 12 tests de la version 0.3.0a3 portent sur les contrôles de schéma, la démo et l’import CSV. Ils nécessitent SQLite 3.37+ dans Python. Les 18 nouveaux tests portent sur la génération directe et son intégration. Les tests de navigateur, d’installation et les exemples en processus séparés complètent cette suite.

La première tentative avec LeakSanitizer a échoué au démarrage de cet outil sous le traçage système. Le passage suivant a conservé AddressSanitizer et UndefinedBehaviorSanitizer en désactivant la détection des fuites. Le compteur d’objets de TITUS reste présent. Un contrôle indépendant des fuites reste nécessaire. Les navigateurs mobiles correspondent à des fenêtres Chromium redimensionnées. L’installation de l’extension est vérifiée avec la CLI de VS Code. L’environnement ne permet pas de lancer l’interface de bureau. Un hôte simulé a testé les commandes et exécuté les actions Run et Check avec le vrai programme en ligne de commande. Les essais ne couvrent pas Safari, un vrai téléphone, macOS, Windows, la charge de production ou un audit externe.

## Reproduire sur Linux

Utiliser un dossier propre avec Python 3.11+, les bibliothèques de développement SQLite et OpenSSL 3.5+, et GCC ou Clang. Les commandes de navigateur nécessitent Chromium et Playwright. On peut renseigner CHROMIUM avec le chemin du navigateur.

```bash
python3 install.py
source .venv/bin/activate
python -m pip install -e ".[dev,browser]"
python -m unittest discover -s tests -v
python tools/canary.py --native --direct
python tools/once_canary.py
python tools/once_canary.py --direct
titus demo compiler
titus demo all
titus demo schema
python -m playwright install chromium
python tools/studio_canary.py
python tools/browser_canary.py --native --page TITUS-Demo.html
python -m build
python -m twine check --strict dist/*
python tools/check_package.py --native
```

Sur une machine qui autorise la détection des fuites, utiliser aussi `make sanitize`. Le [rapport historique](VALIDATION_0.2.md) reste consultable.
