# TITUS cryptographic formats • version 1

This note specifies interoperability between TITUS engines. The envelope is an experimental project format. It has not been independently reviewed. Native operations delegate to OpenSSL EVP. The interpreter uses PyCA cryptography. No private-key arithmetic is implemented by TITUS.

## Text and public keys

Messages are UTF-8 bytes with no implicit Unicode normalization. The maximum message length for these operations is 16 MiB. Public keys and signatures use lowercase hexadecimal encoding, with no separators. Invalid public data or signatures of the wrong length cause verification to return `False`. Incorrect argument types can raise a language error.

| Operation | Representation |
|---|---|
| ML-DSA-65 public key | 1,952 raw bytes |
| ML-DSA-65 signature | 3,309 bytes, pure mode with empty context |
| ML-KEM-768 public key | 1,184 raw bytes |
| Private key | Opaque local object. Only encrypted file export is supported. |

## Envelope

`encrypt(message, recipient.public)` returns the literal ASCII prefix `titus1.` followed by lowercase hexadecimal of the concatenation below. Offsets refer to decoded bytes.

| Offset | Size | Data |
|---|---|---|
| 0 | 1,088 bytes | Fresh ML-KEM-768 encapsulation |
| 1,088 | 12 bytes | Random AES-GCM nonce |
| 1,100 | Message byte length | AES-256-GCM ciphertext |
| End minus 16 | 16 bytes | Authentication tag |

Each envelope uses a new encapsulation. The 32-byte shared secret feeds HKDF-SHA-256 with the default all-zero salt, 32 bytes of output and the following ASCII info string.

```text
TITUS/1:ML-KEM-768+HKDF-SHA256+AES-256-GCM
```

The same string followed by the raw encapsulation forms the associated data. An invalid version, length, encoding, recipient or tag results in `decryption failed`. Applications must not consume unverified plaintext. The envelope has no sender identity, expiration, key directory, forward secrecy or replay policy. Verify recipient public keys through an authenticated channel.

## Private key files

Both engines write encrypted PKCS#8 PEM. The native engine selects the provider's seed-only PKCS#8 representation for compatibility with the interpreter. OpenSSL writes a password-encrypted container with AES-256-CBC. PyCA uses `BestAvailableEncryption`. The encryption settings of the underlying libraries may evolve. This is a local storage feature with a high-entropy secret. Applications remain responsible for authenticating stored keys.

Set `TITUS_KEY_PASSWORD` to the lowercase hex representation of 32 independently random bytes. The 64 ASCII characters serve as the container password. The runtime checks the syntax. It cannot measure the entropy. Supply it with a secret manager. Avoid human phrases, source files, command arguments and logs. A process with access to the environment can read the value. Losing it can make the corresponding data unrecoverable.

Use a protected directory and an explicit `allow key "identity.pem"`. Local ASCII basenames can contain letters, digits, dot, underscore and hyphen, ending in `.pem`. A leading dot or directory component is forbidden. Files use exclusive creation with mode `0600` and no symlink following. Loading checks ownership, permissions, regular-file status, a single hard link, the encryption header, a 64 KiB size ceiling and the key family. Only open files from trusted sources. Protect the file's integrity and check the expected public identity when restoring.

For rotation, create a new filename and key pair, authenticate and distribute the new public key, then verify that both required recovery paths work before retiring older material. Preserve older decryption keys securely while any retained message needs them. Redaction protects routine display only. TITUS does not promise zeroization of all temporary storage.

## References

- [NIST FIPS 204, ML-DSA](https://csrc.nist.gov/pubs/fips/204/final)
- [NIST FIPS 203, ML-KEM](https://csrc.nist.gov/pubs/fips/203/final)
- [PyCA ML-DSA](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/mldsa/) and [PyCA ML-KEM](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/mlkem/)
- [PyCA AES-GCM](https://cryptography.io/en/stable/hazmat/primitives/aead/) and [HKDF](https://cryptography.io/en/stable/hazmat/primitives/key-derivation-functions/)
- [OpenSSL ML-DSA keys](https://docs.openssl.org/3.5/man7/EVP_PKEY-ML-DSA/) and [ML-KEM keys](https://docs.openssl.org/3.5/man7/EVP_PKEY-ML-KEM/)
