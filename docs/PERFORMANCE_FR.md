# Performances de TITUS 0.10.0

Le [relevé de la version publiée](../benchmarks/release.tsv) sur Debian 13 x86-64 mesure 16,908 s avec un travailleur et 5,456 s avec quatre sur 10 000 commandes par lots. Le débit est multiplié par 3,10 sur ce scénario, avec trois essais par variante. La médiane de 50 000 lectures de prix atteint 12,656 ms sur 21 essais. Les mesures suivantes concernent les versions de développement.

Pour une boutique, la décision importante est de savoir si chaque vente exige une réponse immédiate. Si oui, utilisez le [traitement séquentiel](../benchmarks/batch.titus). Pour une file déjà remplie, comparez le même travail [par lots](../benchmarks/batched.titus). Chaque article est vérifié, chiffré, inséré, relu et déchiffré. La connexion SQLite reste sur le fil principal.

| Mesure sur Linux x86-64 | Première série | Deuxième série |
| --- | ---: | ---: |
| 10 000 commandes, boucle séquentielle | 17,381 s | 18,790 s |
| 10 000 commandes, lots de 1 000, un travailleur | 16,748 s | 17,122 s |
| Mêmes lots, quatre travailleurs | 5,739 s | 5,570 s |
| 50 000 lectures du prix pour la même clé | 14,492 ms | 16,809 ms |
| Compilation directe du programme de commande | 11,217 ms | 33,226 ms |
| Compilation via C11 avec runtime prêt | 122,676 ms | 107,634 ms |

Le rapport de débit entre quatre travailleurs et un seul est de 2,92 puis 3,07. Les lots retardent la première écriture. Les essais ne sollicitent ni réseau ni stockage durable. Les médianes de temps proviennent de trois répétitions pour les ventes, de 21 pour les lectures et de neuf pour chaque compilation. La compilation est chronométrée séparément de l’exécution.

La première série compare aussi la version de développement 0.9 à la 0.10. Les lectures demandent 19,1 % de temps en moins. En revanche, les 256 cycles cryptographiques isolés prennent 8,2 % de plus et les ventes séquentielles 1,1 % de plus. Le faible nombre de répétitions sur les lots invite à refaire l’essai sur son propre matériel.

## Refaire les mesures

À la racine du dépôt sous Linux x86-64, utilisez Bash 5 et les [outils de développement](../selfhost/README.md) pour le parcours C11.

```sh
bash benchmarks/run.sh full
```

Le script compare chaque sortie à son résultat attendu. Le mode court sans argument évite C11 et les ventes longues. Consultez le [protocole et les programmes](../benchmarks/), les [échantillons](../benchmarks/samples.json) et le [second relevé](../benchmarks/recheck.tsv). La [campagne 0.7](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/PERFORMANCE_FR.md) utilisait d’autres programmes.
