# Du code TITUS à l’exécutable

Le [parseur](../titus/core/parse.titus) et les [modules en TITUS](../selfhost/src/) constituent le compilateur. Le [Makefile](../selfhost/Makefile) fixe l’ordre d’assemblage. Le contrôle de types précède l’interprétation et la génération. Le générateur direct inscrit le code machine et les constantes dans une image de runtime adaptée à la cible. La zone disponible fait 2 Mio. Le programme construit peut s’exécuter sans le compilateur.

## Vérifier l’auto-compilation

Sous Linux x86-64, à la racine d’une copie propre, le compilateur livré peut reconstruire sa propre image sans outil dans le chemin de recherche.

```sh
T="$PWD/platforms/linux-x86_64/bin/titus"
PATH=/no-tools "$T" self platforms/compiler.titus --target linux-x86_64 -o rebuilt
cmp rebuilt "$T"
```

Un code de sortie nul de `cmp` établit l’identité des fichiers. Pour reconstruire le runtime, il faut une chaîne C, les bibliothèques de développement et les sources. La [procédure complète](../selfhost/README.md) distingue l’amorce C générée, les compilations successives et le contrôle sans Python ni Rust. Les [résultats par plateforme](VALIDATION.md) indiquent quels exécutables ont été lancés.

[Compilateur 0.7](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/COMPILATEUR_FR.md)
