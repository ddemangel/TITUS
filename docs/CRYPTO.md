# TITUS cryptographic formats • version 1

> Archive 0.7 · [Document historique complet](https://github.com/ddemangel/TITUS/blob/v0.7.0/docs/CRYPTO.md) · [TITUS 0.10](../README.md) · [Guide actuel](GUIDE_FR.md) · [Migration](../MANUAL.md)

## Linux native preview

The [single-message example](../examples/quickstart/01_sign_message.titus) and [encrypted note](../examples/quickstart/02_encrypt_note.titus) use ephemeral keys. The [batch example](../selfhost/tests/batch.titus) checks the position of messages after parallel execution. Worker counts range from 1 through 16. A failed batch decryption returns no partial list. Separate database writes require explicit transaction handling.

The [Linux runtime](../titus/native/crypto.c) calls OpenSSL. Desktop previews omit those operations. Use synthetic inputs and review [the security model](../SECURITY.md) before testing. Keep trusted verification keys separate from the files being checked.
