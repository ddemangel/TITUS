# Une commande reçue trois fois doit-elle vider le stock ?

TITUS 0.6.0a1 · Atelier pratique · 27 décembre 2026

Ouvrir [Studio](../titus/studio.html) dans un navigateur. Les cinq premiers choix lancent deux programmes TITUS sur des bases neuves. Les boutons **Avant** et **Avec correction** affichent leurs sources. Les deux sorties sont calculées à chaque exécution. Les modifications restent indépendantes, donc changer les mêmes données dans les deux onglets pour conserver un essai comparable. Aucun service réel ne reçoit de requête.

| Incident | Résultat du programme initial | Résultat corrigé | Règle décisive |
|---|---|---|---|
| Une commande de deux articles arrive trois fois | Il reste 4 articles sur 10 | Il en reste 8 | Un reçu par opération métier |
| Deux tâches de 70 et une relance sur un budget de 100 | 210 engagés, solde affiché de 30 | 70 engagés, solde de 30 | Vérifier le débit et enregistrer la tâche ensemble |
| Un agent change la destination après approbation | 3 actions dont une en production | 1 action de test | Vérifier l’action reçue et dédupliquer la demande |
| Une route de transport est momentanément absente | 1 colis sans envoi, puis 3 colis et 2 envois | 0 colis orphelin, puis 1 colis et 1 envoi | Lier le colis et son message dans une transaction |
| Les révisions arrivent dans l’ordre 3, 3, 2 | Le colis revient à « En transit » | Il reste « Livré » | Garder la révision la plus élevée |

## 1. Commande en triple

[Avant](../titus/apps/stock/before.titus) · [Correction](../titus/apps/stock/main.titus) · `titus demo stock`

Le client a commandé deux articles. La notification est délivrée trois fois. Une vérification de stock seule accepte chaque demande tant que le solde suffit. Dans le programme corrigé, un identifiant stable rattache les trois tentatives à la même commande. Remplacer le dernier `order-42` par `order-43` dans le programme corrigé. Il reste alors six articles.

Utiliser une clé d’opération stable fournie par une source authentifiée. Si deux événements techniques différents désignent le même achat, un identifiant de livraison différent à chaque tentative est insuffisant. [Stripe documente les doublons et les arrivées hors ordre](https://docs.stripe.com/webhooks). [GitHub décrit la conservation de l’identifiant lors d’une nouvelle livraison](https://docs.github.com/en/webhooks/using-webhooks/best-practices-for-using-webhooks).

## 2. Un solde correct et une file trop chère

[Avant](../titus/apps/budget/before.titus) · [Correction](../titus/apps/budget/main.titus) · `titus demo budget`

Le quota est une règle de cette application de démonstration. TITUS ne facture rien et ne limite pas le nombre de programmes. Aucun modèle d’IA, compte ou abonnement n’intervient ici.

Un atelier de fabrication dispose de 100 minutes de machine. Les travaux A et B demandent chacun 70 minutes. Le premier est retransmis après une coupure. Seul A peut démarrer et sa deuxième demande doit être reconnue. Les crédits représentent ici les minutes réservées.

Le piège est visible sur les deux lignes du bas. Une instruction UPDATE peut réussir sans toucher une seule ligne. Si le programme insère ensuite le travail sans contrôler le débit, le compteur reste crédible et la file coûte trop cher. Les deux variantes utilisent la même condition SQL.

```titus
result = once(db, "demo/reserve", job)
  db sql
    UPDATE budget SET available = available - {cost}
    WHERE team = 'demo' AND {cost} > 0 AND available >= {cost}
  db sql
    INSERT INTO jobs VALUES ({job}, {cost})
```

Ce fragment appartient au programme complet lié ci-dessus. La première demande A débite 70 et crée une tâche. La demande B manque de crédits et la relance de A n’a aucun nouvel effet. Changer le coût à 40 pour admettre les deux tâches et conserver 20 crédits. Une file de travaux d’IA pourrait employer cette règle pour réserver une estimation. Le règlement du coût réel, les annulations et la libération des réservations demandent des opérations distinctes.

## 3. L’action exacte qu’un humain a approuvée

[Avant](../titus/apps/agent/before.titus) · [Correction](../titus/apps/agent/main.titus) · `titus demo agent`

La première version vérifie toujours la copie approuvée et enregistre une autre variable, celle fournie par le demandeur. La correction vérifie le contenu exact à mettre en file. Le changement de destination échoue. La seconde présentation de l’action valide réutilise le reçu existant. Retirer seulement `once` tout en conservant la vérification produirait deux actions de test.

L’exemple simule une approbation avec une clé éphémère. Il n’exécute aucun déploiement. Dans un système réel, séparer l’autorité de signature de l’agent, fixer une durée de validité et inclure l’identité, la destination, les arguments et la version de l’objet dans une représentation non ambiguë. Un agent qui choisirait lui-même la clé de confiance ne prouverait aucune approbation. [OWASP décrit les risques associés aux actions déléguées](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/).

## 4. Le colis existe, le message manque

[Avant](../titus/apps/outbox/before.titus) · [Correction](../titus/apps/outbox/main.titus) · `titus demo outbox`

La première tentative crée un colis. Aucune route ne correspond à la seconde écriture. Le programme corrigé annule les deux opérations et leur reçu. Au retour de la route, le même identifiant peut aboutir. La tentative suivante ne crée aucun doublon. Le test vérifie la présence d’un message en attente dans SQLite. Le transport vers un service externe exige un processus qui relève les messages et un destinataire qui reconnaît les relances. Voir [le modèle de boîte d’envoi transactionnelle d’AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html).

## 5. Un colis livré repasse en transit

[Avant](../titus/apps/status/before.titus) · [Correction](../titus/apps/status/main.titus) · `titus demo status`

Une déduplication seule laisse passer la première livraison tardive de la révision 2. Ici, le transporteur fictif garantit des révisions croissantes par colis et fournit des états complets. La condition SQL conserve l’état le plus récent. La révision antérieure laisse la ligne inchangée. Un numéro identique accompagné d’une valeur différente déclenche un conflit. Sans révision fiable, il faut par exemple relire l’état auprès de la source. Une date seule ne suffit pas toujours à ordonner des événements.

## Contrat de la préversion

- `once(db, domaine, identifiant)` accepte seulement des blocs `db sql` sur la même connexion, avec INSERT, UPDATE ou DELETE. Les valeurs liées sont des entiers ou des textes. Les deux identifiants sont des textes de 1 à 256 octets UTF-8 sans caractère nul. Séparer chaque client et chaque opération dans le domaine. Ne jamais fabriquer une nouvelle clé à chaque tentative.
- La première application associe les écritures et un reçu au sein de la même transaction SQLite `BEGIN IMMEDIATE`. En cas de contention durable, une erreur peut remonter à l’application. Les processus doivent partager le même fichier pour partager les reçus.
- Avec `result = once(...)`, le résultat vaut `applied` après validation, `replay` lors d’une répétition identique ou `rejected` si une opération ne touche aucune ligne. Dans ce dernier cas, tout le bloc est annulé. Sans affectation, zéro ligne provoque une erreur. Plusieurs lignes directement touchées, une erreur SQL ou un conflit provoquent toujours une erreur. Une contrainte SQL n’est donc pas assimilée à un refus métier.
- Le reçu conserve le domaine et l’identifiant en clair et l’empreinte SHA-256 du SQL préparé et des paramètres typés, dans l’ordre. Une modification du SQL préparé, y compris certains changements d’espaces, peut provoquer un conflit. Tester les anciens messages lors d’une migration. Cette empreinte ne porte ni sur les données non liées, ni sur les résultats d’une lecture, ni sur un schéma. Les écritures avec horloge, chiffrement aléatoire ou nouveaux identifiants à chaque tentative demandent une conception adaptée.
- Réserver `__titus_once_v1` à TITUS. La préversion ne purge aucun reçu. Une suppression, un retour à une ancienne sauvegarde ou une autre base peut permettre une nouvelle application. Les exemples Studio repartent de zéro. Un fichier persistant en CLI est indispensable pour survivre au redémarrage. Employer des identifiants sans données sensibles.
- Les décomptes SQLite portent sur les [lignes touchées directement](https://www.sqlite.org/c3ref/changes.html). Une mise à jour qui conserve la même valeur peut compter comme une ligne. Tenir compte des effets annexes, déclencheurs, cascades et remplacements. Un reçu local ne rend pas un appel HTTP, un paiement ou un envoi distribué unique. Les autorisations et règles métier restent à définir. Voir aussi les [transactions SQLite](https://www.sqlite.org/lang_transaction.html) et les [recommandations AWS sur les relances](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/).

## Refaire les essais

Depuis le dossier TITUS, après installation et activation de l’environnement local, exécuter les commandes suivantes. Le compilateur requiert un outil C11, SQLite et les en-têtes et bibliothèques OpenSSL. Les démonstrations de signature natives requièrent OpenSSL 3.5 ou supérieur.

```bash
titus demo cases
titus new budget essai-quota
titus check essai-quota/main.titus
titus build essai-quota/main.titus
./essai-quota/main
python tools/once_canary.py
```

Le dernier outil crée ses propres répertoires temporaires. Il met en concurrence 12 interpréteurs et 12 exécutables sur le même fichier, puis recommence avec deux identifiants. Il tue ensuite son propre processus de test entre le débit et la mise en file, vérifie le retour au solde initial et relance par les deux moteurs. Le programme imprime les résultats en JSON. Aucune base de production n’est ouverte.
