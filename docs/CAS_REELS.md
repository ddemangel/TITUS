# Une commande reçue trois fois doit-elle vider le stock ?

> Archive 0.7 · [Document historique complet](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/CAS_REELS.md) · [TITUS 0.10](../README.md) · [Guide actuel](GUIDE_FR.md) · [Migration](../MANUAL.md)

## Une vente, trois livraisons

Dans `titus demo shop`, le [client](../titus/apps/shop/client.titus) transmet le même ordre signé avec le même identifiant. Le [serveur](../titus/apps/shop/server.titus) relit la commande existante pour une nouvelle tentative identique. Un message modifié sans nouvelle signature reçoit 403. Une nouvelle signature avec le même identifiant et un contenu différent reçoit 409. Le stock final est de huit carnets.

La [transaction de test](../selfhost/tests/guard.titus) montre aussi comment une écriture refusée peut laisser son identifiant disponible pour un nouvel essai. Les données, les clés et le réseau local de cette démonstration ne conviennent pas à un service de paiement.
