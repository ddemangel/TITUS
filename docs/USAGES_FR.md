# Pourquoi choisir TITUS pour un traitement local ?

Un atelier perd sa connexion. Au redémarrage, le collecteur renvoie des relevés déjà importés. Le compteur affiche-t-il deux fois la consommation réelle ? L’exemple `meter` montre comment faire porter la décision sur l’identité d’un relevé et sur les écritures qui vont ensemble.

## Le test que vous pouvez refaire

Après [installation](GUIDE_FR.md), lancez `titus demo meter`. Chaque lancement effectue deux imports dans une base de test commune, puis supprime cette base.

| Événement | Premier import | Second import |
|---|---|---|
| A-01, 750 Wh | Ajout | Déjà reçu |
| B-01, 600 Wh | Ajout | Déjà reçu |
| A-01, 750 Wh | Déjà reçu | Déjà reçu |
| C-01, 0 Wh | Refus | Refus |
| Bilan | **2 relevés, 1,35 kWh** | **2 relevés, 1,35 kWh** |

Le [programme complet](../titus/apps/meter/main.titus) lit un CSV et un seuil JSON. Il enregistre des wattheures entiers, réserve une place dans le total et ajoute la ligne au journal dans une transaction SQLite. La division intervient à l’affichage. La règle de démonstration exclut les mesures nulles. Un vrai compteur qui signale légitimement zéro demande une règle adaptée.

Le bloc suivant est extrait du programme. Avec une variable de retour, zéro ligne modifiée annule le groupe et renvoie `rejected`. Une répétition identique renvoie `replay`. La même identité avec des valeurs différentes arrête l’import pour faire examiner le conflit.

```titus
status = once(db, "workshop/energy", row.id)
  db sql
    UPDATE totals SET wh = wh + {wh}
    WHERE id = 1 AND {wh} > 0 AND wh <= 9223372036854775807 - {wh}
  db sql
    INSERT INTO readings (id, wh) VALUES ({row.id}, {wh})
```

Pour conserver la base sur votre machine, choisissez un répertoire neuf et utilisez l’environnement Python activé.

```bash
titus new meter essai
titusc essai/main.titus --backend bytecode
python -I essai/main.pyz
python -I essai/main.pyz
```

Dans `essai/events.csv`, remplacez ensuite les deux valeurs 750 de A-01 par 800 et relancez le programme. Vous obtiendrez `once conflict`. Remettez les valeurs initiales et relancez pour vérifier que le total vaut toujours 1,35 kWh. L’unité de reprise est le relevé. Les lignes précédentes déjà validées restent enregistrées si une ligne ultérieure échoue.

## Où les fonctions intégrées changent le travail

| Domaine et incident | Commande | Propriété observable | Limite à prendre en compte |
|---|---|---|---|
| Stock hors ligne, même bon reçu trois fois | `titus demo stock` | 8 unités restent sur 10 après une réservation de 2 | L’identifiant doit rester stable après redémarrage |
| Travaux de calcul, deux réservations concurrentes | `titus demo budget` puis `python tools/once_canary.py --direct --bytecode` | Sur 100 crédits, une seule tâche de 70 passe dans le test à 24 processus | Une seule base locale. La démo ne facture aucun service |
| Migration d’une application, deux colonnes texte permutées | `titus demo schema` | Le contrôle préalable révèle l’inversion avant de livrer à la mauvaise adresse | Comparaison de colonnes sur une sauvegarde figée. Les déclencheurs et index restent hors champ |
| Automatisation, approbation de test réutilisée en production | `titus demo agent` | La destination modifiée est rejetée et une seule action va en file | Le programme simule l’approbation. Il ne publie rien |
| Rapports de mesure modifiés après signature | `titus demo audit` | Une modification du rapport est signalée | Il faut distribuer la clé publique par une voie de confiance. La signature ne prouve pas l’exactitude scientifique |
| Transport, arrêt après la création d’un colis | `titus demo outbox` | L’envoi à effectuer reste associé à la création du colis | Le service distant doit aussi reconnaître les doublons |
| Synchronisation, révision 2 reçue après la 3 | `titus demo status` | Le dernier état valide reste « Livré » | Le producteur doit attribuer des numéros de révision cohérents |

## Vitesse, fiabilité et sécurité

**Temps de lancement.** Pour des commandes courtes relancées souvent, compiler localement en C11 ou en assembleur direct évite de démarrer un interpréteur Python à chaque lancement. Mesurer séparément le démarrage, le calcul et les accès disque sur la machine cible. Les coûts d’une base distante ou d’une connexion internet peuvent dominer ce gain.

**Fiabilité.** Les paramètres SQL, les conditions de mise à jour et les reçus de `once` permettent de relire la règle dans le code métier. Chaque requête du bloc doit toucher exactement une ligne pour valider l’ensemble. Le reçu et les modifications sont validés ensemble. Un changement du texte SQL ou des valeurs peut entraîner un conflit volontaire. Prévoir une politique de conservation et de migration avant de faire évoluer un traitement.

**Réduction des erreurs.** Les valeurs entre accolades deviennent des paramètres SQL. `titus check` utilise les déclarations de tables pour repérer une colonne inconnue dans le sous-ensemble natif. `--against` ajoute une comparaison avec un instantané fermé. Le contrôle dissocie la vérification d’un programme de son exécution. Le profil dynamique garde les paramètres liés mais ne fournit pas cette analyse statique.

**Périmètre.** Les démos utilisent des données fictives. Les déclarations d’accès facilitent la revue, mais un auteur peut accorder des droits à son propre programme. Les applications exposées au réseau public, les opérations financières réelles, les systèmes critiques, le calcul à débit soutenu ou la coordination distribuée exigent des évaluations supplémentaires. Voir [le modèle de sécurité](../SECURITY.md) et [les vérifications réalisées](VALIDATION.md).
