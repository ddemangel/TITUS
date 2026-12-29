# TITUS après la version 0.10.0

La [validation actuelle](VALIDATION.md) couvre les 46 programmes fournis et le profil de bureau réduit. Elle ne démontre ni la compatibilité universelle du langage ni l’aptitude à la production.

| Priorité | Preuve recherchée |
| --- | --- |
| Compatibilité | Étendre les tests sur les exceptions entre fonctions, les valeurs dynamiques et les applications historiques avant chaque migration. |
| Performances | Mesurer séparément la première réponse, le débit et la mémoire. Améliorer les opérations cryptographiques séquentielles sans affaiblir les contrôles. |
| Distribution | Étendre les profils de bureau, vérifier les installateurs et la signature des binaires sur chaque système. |
| Outils | Enrichir les diagnostics et leurs exemples exécutables en conservant le contrat JSON des éditeurs. |

Les changements destinés à une version stable doivent être évalués sur des applications réelles et faire l’objet d’un examen de sécurité indépendant. [Feuille de route historique](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/ROADMAP_FR.md)
