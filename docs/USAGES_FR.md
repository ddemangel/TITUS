# Pourquoi choisir TITUS pour un traitement local ?

> Archive 0.7 · [Document historique complet](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/USAGES_FR.md) · [TITUS 0.10](../README.md) · [Guide actuel](GUIDE_FR.md) · [Migration](../MANUAL.md)

| Problème | Démonstration Linux | Source à lire |
| --- | --- | --- |
| Double livraison d’une vente | `titus demo shop` | [Transaction du serveur](../titus/apps/shop/server.titus) |
| Import de noms multilingues | `titus demo database` | [Lecture du CSV](../titus/apps/database/import.titus) |
| Doublon dans les données d’un capteur | `titus demo stream` | [Traitement des événements](../titus/apps/stream/main.titus) |
| Retrouver un rapport modifié | `titus run examples/quickstart/05_admin_report.titus` | [Empreinte et signature](../examples/quickstart/05_admin_report.titus) |
| Vérifier plusieurs commandes en parallèle | `titus demo batch` | [Résultats par position](../selfhost/tests/batch.titus) |

Les [mesures de débit](PERFORMANCE_FR.md) aident à choisir entre une réponse individuelle et le traitement d’une file.
