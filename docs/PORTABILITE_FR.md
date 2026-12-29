# Transporter un programme entre TITUS, Python et Rust

> Archive 0.7 · [Document historique complet](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/PORTABILITE_FR.md) · [TITUS 0.10](../README.md) · [Guide actuel](GUIDE_FR.md) · [Migration](../MANUAL.md)

## Aller et retour avec la chaîne native

Depuis la racine du dépôt sous Linux x86-64, essayez les trois syntaxes sur un seul exemple. Les fichiers générés sont analysés sans lancer Python ou Rust.

```sh
export PATH="$PWD/platforms/linux-x86_64/bin:$PATH"
mkdir -p build
titus convert examples/quickstart/01_sign_message.titus --to python -o build/sign.py
titus convert build/sign.py --to rust -o build/sign.rs
titus convert build/sign.rs --to titus -o build/sign.titus
titus run build/sign.titus
```

Le résultat attendu est `True`, puis `False`. Pour exécuter un projet dans une langue de destination, utilisez `--project` avec un dossier neuf et installez les outils de cette langue. La conversion couvre les [cinq exemples](../examples/README.md) et leur sous-ensemble commun. L’import complet de logiciels et de bibliothèques externes est hors périmètre.
