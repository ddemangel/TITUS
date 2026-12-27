# TITUS 0.6.0a1 · Atelier pratique

La démonstration de migration `titus demo schema`, les six applications initiales et [les cinq nouveaux incidents](CAS_REELS.md) utilisent des données fictives. Pour découvrir le langage sans installer Python, ouvrir [Studio](../titus/studio.html) dans un navigateur récent après extraction. Pour lancer les applications complètes, se placer à la racine du dossier et utiliser Python 3.11 ou plus récent avec pip et venv.

```bash
python3 install.py
source .venv/bin/activate
titus demo all
```

La commande d’installation crée le dossier .venv, installe TITUS depuis les sources ou la distribution locale correspondante et lance la première démonstration. La récupération des dépendances Python peut nécessiter Internet. L’éditeur fonctionne hors ligne. Les chemins des données sont relatifs au fichier TITUS. Les sorties nouvelles sont créées exclusivement. Pour répéter un atelier qui écrit des fichiers, choisir un autre dossier.

## 1. Commande protégée

```bash
titus demo
titus demo --source
titus new orders commande
titus check commande/main.titus
titus build commande/main.titus
./commande/main
```

Le [programme](../titus/apps/orders/main.titus) signe le texte « 42 | 2 carnets » puis vérifie deux entrées. L’entrée contenant « 20 » est refusée. Le texte valide est chiffré et stocké dans une table temporaire avec une valeur liée. Le programme lit ensuite le nombre de lignes et le message déchiffré. L’interpréteur et l’exécutable doivent afficher la même chose.

La compilation nécessite un compilateur C11 compatible GCC ou Clang, SQLite et OpenSSL 3.5+ avec leurs en-têtes de développement. Sur Mac, voir le [guide](GUIDE_FR.md). Les essais locaux de cette préversion ont été réalisés sur Linux.

Dans Studio, choisis **Commande signée**, puis clique sur **Essayer avec 2 carnets**. Les deux messages identiques passent la vérification. La démo montre qu’une signature valide peut être présentée deux fois. Une application réelle devra notamment contrôler l’unicité de l’identifiant et la période de validité. Pour un exemple qui signe l’enveloppe chiffrée, voir [orders.titus](../examples/orders.titus).

## 2. Vault, Sign et Audit

Les commandes `titus demo vault`, `titus demo sign` et `titus demo audit` préparent et effacent leurs propres données temporaires. Pour lire et modifier les fichiers générés, suivre les ateliers ci-dessous dans une même session de terminal. Chaque exemple crée une nouvelle identité. Les clés privées persistantes nécessitent les permissions POSIX.

```bash
export TITUS_KEY_PASSWORD="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

Ce secret de test existe dans l’environnement de cette session. Après sa perte, les clés sauvegardées ne seront plus accessibles. Utiliser uniquement des fichiers d’essai, garder les originaux et séparer les clés publiques de confiance des documents reçus.

### Vault · Restaurer les octets d’origine

```bash
titus new vault coffre
titus coffre/seal.titus
titus coffre/open.titus
cmp coffre/sample.bin coffre/recovered.bin
```

[seal.titus](../titus/apps/vault/seal.titus) lit les octets en base64, les chiffre et conserve la clé dans un fichier PKCS#8 protégé. [open.titus](../titus/apps/vault/open.titus) recharge cette clé dans un autre processus et écrit les octets déchiffrés. Une comparaison réussie avec cmp reste silencieuse. Le texte chiffré accepte au maximum 16 Mio avant chiffrement. L’encodage base64 limite donc le fichier brut à 12 Mio. Le programme travaille en mémoire.

### Sign · Vérifier un document

```bash
titus new sign signature
titus signature/sign.titus
titus signature/verify.titus
```

[sign.titus](../titus/apps/sign/sign.titus) signe la représentation base64 exacte du fichier puis écrit la signature et la clé publique. [verify.titus](../titus/apps/sign/verify.titus) ne lit aucune clé privée. Modifier un seul caractère dans la copie de document.txt et relancer la vérification. Le code de sortie attendu vaut 1. La clé publique de démonstration est placée dans le même dossier par commodité. Pour vérifier un tiers, utiliser une référence authentifiée séparément.

### Audit · Contrôler un rapport scientifique

```bash
titus new audit mesures
titus mesures/audit.titus
titus mesures/verify.titus
unset TITUS_KEY_PASSWORD
```

[audit.titus](../titus/apps/audit/audit.titus) crée un manifeste JSON contenant le nom du CSV, le nombre de lignes de données et son empreinte SHA-256. [verify.titus](../titus/apps/audit/verify.titus) vérifie la signature du manifeste puis l’empreinte et le nombre de lignes. Modifier une valeur dans report.csv et relancer la vérification. Le message attendu est « report changed ». Ce contrôle porte sur l’intégrité du fichier. Les trois mesures sont synthétiques. L’intégration directe à DataAudit reste à réaliser.

## 3. Database · Retrouver les données après fermeture

```bash
titus new database stock
titus stock/import.titus
titus stock/list.titus
```

[import.titus](../titus/apps/database/import.titus) importe des champs CSV avec virgule, apostrophe et caractères japonais. [list.titus](../titus/apps/database/list.titus) rouvre la base sur disque dans un nouveau processus. Modifier une quantité et répéter l’import. La ligne portant le même identifiant est remplacée. Chaque instruction réussie est validée séparément. Une erreur au milieu d’un fichier peut laisser un import partiel.

## 4. API · Écrire et relire une commande

`titus demo api` réserve un port temporaire, exécute un POST puis deux GET en parallèle côté client et ferme le serveur. Pour examiner les échanges, lancer dans un premier terminal activé

```bash
titus new api service
titus service/server.titus
```

Puis, dans un autre terminal depuis la même racine

```bash
source .venv/bin/activate
titus service/client.titus
```

Le [serveur](../titus/apps/api/server.titus) traite successivement les requêtes locales sur le port 8765. Le [client](../titus/apps/api/client.titus) envoie l’ordre 42, contrôle la disponibilité et affiche la liste. Une seconde insertion du même identifiant entraîne une erreur SQLite et une réponse HTTP 500 dans cet exemple minimal. Interrompre le serveur avec Ctrl+C pour réinitialiser la base. Pour changer le port, modifier les deux fichiers.

Le serveur est réservé au développement local, sans authentification. Le client accepte une origine HTTPS autorisée ou HTTP sur 127.0.0.1. La déclaration `allow network "api.example.com"` désigne HTTPS sur le port 443. La réponse doit être de type JSON et peser au plus 1 Mio. Les redirections sont refusées. Le délai des opérations réseau est de cinq secondes, hors délai global de résolution. Jusqu’à quatre GET peuvent progresser simultanément. Conserver au plus seize tâches en attente et appeler `wait` une seule fois par tâche.

## 5. Modules locaux

Créer deux fichiers dans un nouveau répertoire. Dans prices.titus

```titus
function net(price, discount)
  return price - discount
```

Dans main.titus

```titus
use prices
print net(100, 15)
```

Depuis le dossier des deux fichiers avec le même environnement actif

```bash
titus pkg add prices.titus
titus pkg list
titus pkg check
titus main.titus
titus check main.titus
titus build main.titus
./main
```

La sortie est 85. L’installation copie le fichier sous modules et inscrit son empreinte dans titus.lock. Les deux moteurs refusent un module modifié après installation. Un paquet local peut déclarer des types et des fonctions. Les noms sont partagés avec le programme principal. Les dépendances transitives et le registre distant ne font pas partie de cette préversion. Le verrou détecte une différence depuis la copie locale. Il n’authentifie pas l’auteur.

## 6. Éditeur et VS Code

Dans Studio, le sélecteur propose cinq paires avant et après correction, huit programmes et une page vierge. Modifier le code, puis appuyer sur Cmd+Entrée ou Ctrl+Entrée. Le bouton Arrêter termine le calcul. Le bouton Exporter enregistre le source. L’ouverture d’un fichier local demande une exécution explicite. Une limite de 12 secondes s’applique à chaque calcul, avec 200 000 éléments par plage et 65 536 caractères pour le code et la sortie. Les données restent en mémoire.

Pour générer le VSIX depuis les sources, suivre le [guide de l’extension](../editors/vscode/README.md). Dans VS Code, choisir « Extensions › … › Install from VSIX » et sélectionner le paquet obtenu. Renseigner le chemin absolu de .venv/bin/titus dans le réglage utilisateur titus.executable. Ouvrir un fichier .titus dans un espace approuvé. La palette de commandes permet d’exécuter, de vérifier le sous-ensemble natif et de compiler. Les extraits commencent par titus-once, titus-orders, titus-signature, titus-encrypt et titus-jsoncsv. Aucun envoi au Marketplace.

### Contrôle local avant compilation

`titus check commande.titus --against copie.db` est disponible en ligne de commande. Pour reproduire le cas des deux villes et de leurs colonnes inversées, suivre le [guide de migration](GUIDE_FR.md#avant-une-migration).

## 7. Périmètre de la préversion

| Fonction | Interpréteur CLI | Exécutable C11 | Studio hors ligne |
|---|---|---|---|
| Commande, signature, chiffrement et SQLite | Oui | Oui | Oui, en mémoire |
| Bloc once sur SQLite | Oui | Oui, avec libcrypto | Oui, en mémoire |
| Conditions, listes, boucles et fonctions | Oui | Sous-ensemble typé | Oui |
| Contrôle ensure et somme de plage | Oui | Oui | Oui |
| JSON et CSV en mémoire | Oui | Non | Oui |
| Fichiers et réseau déclarés | Oui | Base et clés uniquement | Non |
| Modules locaux contrôlés | Oui | Oui | Non |
| Serveur local et GET concurrents | Oui | Non | Non |
| Clés persistantes | POSIX | POSIX | Non |

Les déclarations allow sont écrites par le programme. Examiner les sources avant toute exécution. Cette préversion reste expérimentale et sans audit indépendant. Consulter le [modèle de sécurité](../SECURITY.md) et les [résultats de validation](VALIDATION.md).
