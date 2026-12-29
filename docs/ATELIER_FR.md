# TITUS 0.10.0 · Atelier pratique

> Archive 0.7 · [Document historique complet](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/ATELIER_FR.md) · [TITUS 0.10](../README.md) · [Guide actuel](GUIDE_FR.md) · [Migration](../MANUAL.md)

## Vérifier une vente de bout en bout

Sur Linux x86-64, dans le dépôt, commencez par le client et le serveur de démonstration. Comparez ensuite le résultat de la commande hors réseau avec sa sortie de référence.

```sh
export PATH="$PWD/platforms/linux-x86_64/bin:$PATH"
titus demo shop
mkdir -p build
titus build examples/quickstart/04_orders_with_signature.titus -o build/receipt
./build/receipt > build/receipt.txt
cmp examples/quickstart/04_orders_with_signature.txt build/receipt.txt
```

Repérez dans le [client](../titus/apps/shop/client.titus) le changement de quantité, puis dans le [serveur](../titus/apps/shop/server.titus) la vérification qui précède la transaction. Analysez pourquoi une signature invalide et une seconde commande valide mais différente obtiennent deux réponses distinctes.
