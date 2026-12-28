# Distribution de TITUS 0.10.0-dev

La préversion native est distribuée dans cinq archives GitHub. Les fichiers de la branche principale, la préversion et la [publication 0.7](https://github.com/ddemangel/TITUS/releases/tag/v0.7.0) ont des rôles distincts. Aucune installation par pip ou Cargo n’est requise pour le nouveau compilateur.

- Le [contrôle continu](../.github/workflows/action.yml) teste les systèmes cibles, les exemples et la chaîne historique séparément. Le [script de distribution](../selfhost/tests/package.sh) crée les archives à partir de la révision Git, vérifie leur lecture puis lance la boutique extraite sur Linux x86-64.
- Le [flux de publication](../.github/workflows/main.yml) attend la réussite des contrôles sur la branche principale et vérifie que la révision testée est encore en tête. Seule la fusion explicitement désignée pour cette préversion déclenche sa création.
- Chaque archive contient les mentions de licence, les exemples et les dossiers `bin` et `lib` de la plateforme. Téléchargez les archives et `SHA256SUMS` depuis [GitHub Releases](https://github.com/ddemangel/TITUS/releases). Le fichier des sommes de la publication porte sur les archives. Le fichier du dépôt porte sur leurs composants natifs et les tests.
- Vérifiez la somme d’une archive Linux avec `sha256sum NOM_DU_FICHIER`, sur macOS avec `shasum -a 256 NOM_DU_FICHIER`, ou sous PowerShell avec `Get-FileHash NOM_DU_FICHIER -Algorithm SHA256`. Comparez sa valeur à la ligne du même nom. Une somme sert à détecter une différence et ne garantit pas la provenance.

[Premières commandes](RELEASE_0.10.0-dev.md) · [Profils](../platforms/NOTICE.md) · [Publication 0.7](../compat/0.7/docs/PUBLICATION_FR.md)
