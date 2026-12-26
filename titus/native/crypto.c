/* Included only when compiling a PQ operation. OpenSSL owns all private key
 * objects. Hex is a transport encoding for public data and envelopes only. */
#include <openssl/crypto.h>
#include <openssl/err.h>
#include <openssl/evp.h>
#include <openssl/kdf.h>
#include <openssl/opensslv.h>
#include <openssl/rand.h>
#if OPENSSL_VERSION_NUMBER < 0x30500000L
#error "TITUS post-quantum operations require OpenSSL 3.5+ headers and libcrypto"
#endif

#define SIGN_ALG "ML-DSA-65"
#define KEM_ALG "ML-KEM-768"
#define ENVELOPE_PREFIX "titus1."
#define KDF_LABEL "TITUS/1:ML-KEM-768+HKDF-SHA256+AES-256-GCM"
enum {
    DSA_PUB = 1952,
    KEM_PUB = 1184,
    SIG_LEN = 3309,
    MAX_MESSAGE = 16 * 1024 * 1024,
    KEM_CT = 1088,
    NONCE_LEN = 12,
    TAG_LEN = 16,
    OVERHEAD = KEM_CT + NONCE_LEN + TAG_LEN,
    PREFIX_LEN = sizeof(ENVELOPE_PREFIX) - 1
};
typedef unsigned char Byte;

static int nibble(char c) {
    if (c >= '0' && c <= '9')
        return c - '0';
    if (c >= 'a' && c <= 'f')
        return c - 'a' + 10;
    return -1;
}

static int unhex(const char *text, Byte *out, size_t n) {
    for (size_t i = 0; i < n; i++) {
        int a = nibble(text[2 * i]), b = nibble(text[2 * i + 1]);
        if (a < 0 || b < 0)
            return 0;
        out[i] = (Byte)((a << 4) | b);
    }
    return 1;
}

static Obj *hex_text(const char *prefix, const Byte *raw, size_t n) {
    const char digits[] = "0123456789abcdef";
    size_t off = strlen(prefix);
    Obj *o = new_obj(TEXT);
    o->len = (long long)(off + 2 * n);
    o->bytes = grow(NULL, off + 2 * n + 1);
    memcpy(o->bytes, prefix, off);
    for (size_t i = 0; i < n; i++) {
        o->bytes[off + 2 * i] = digits[raw[i] >> 4];
        o->bytes[off + 2 * i + 1] = digits[raw[i] & 15];
    }
    o->bytes[o->len] = 0;
    return o;
}

static void free_key(void *p) { EVP_PKEY_free(p); }
static Obj *wrap_pair(EVP_PKEY *pkey, const char *alg) {
    Byte pub[DSA_PUB];
    size_t n = sizeof pub;
    if (!pkey || !EVP_PKEY_is_a(pkey, alg) || EVP_PKEY_get_raw_public_key(pkey, pub, &n) != 1 ||
        n != (strcmp(alg, SIGN_ALG) == 0 ? DSA_PUB : KEM_PUB))
        fail("post-quantum key unavailable; check OpenSSL provider");
    Obj *out = new_obj(RECORD), *priv = new_obj(PRIVATE_KEY), *public = hex_text("", pub, n);
    priv->opaque = pkey;
    priv->destroy = free_key;
    add_obj(out, priv);
    add_obj(out, public);
    release(priv);
    release(public);
    return out;
}

static Obj *pq_generate(const char *alg) {
    return wrap_pair(EVP_PKEY_Q_keygen(NULL, NULL, alg), alg);
}
static EVP_PKEY *pq_private(Obj *o, const char *alg) {
    if (!o || o->kind != PRIVATE_KEY || !EVP_PKEY_is_a(o->opaque, alg))
        fail("expected a matching private key");
    return o->opaque;
}
static EVP_PKEY *pq_public(Obj *o, const char *alg, size_t n) {
    Byte raw[DSA_PUB];
    if (o->len != (long long)(2 * n) || !unhex(o->bytes, raw, n))
        return NULL;
    return EVP_PKEY_new_raw_public_key_ex(NULL, alg, NULL, raw, n);
}

static Obj *pq_sign(Obj *msg, Obj *private_key) {
    if (msg->len > MAX_MESSAGE)
        fail("message exceeds 16 MiB");
    EVP_PKEY *key = pq_private(private_key, SIGN_ALG);
    EVP_MD_CTX *ctx = EVP_MD_CTX_new();
    Byte sig[SIG_LEN];
    size_t n = sizeof sig;
    int ok = ctx && EVP_DigestSignInit(ctx, NULL, NULL, NULL, key) == 1 &&
             EVP_DigestSign(ctx, sig, &n, (const Byte *)msg->bytes, (size_t)msg->len) == 1 &&
             n == sizeof sig;
    EVP_MD_CTX_free(ctx);
    if (!ok)
        fail("signature failed");
    return hex_text("", sig, n);
}

static long long pq_verify(Obj *msg, Obj *signature, Obj *public_key) {
    if (msg->len > MAX_MESSAGE)
        fail("message exceeds 16 MiB");
    Byte sig[SIG_LEN];
    if (signature->len != SIG_LEN * 2 || !unhex(signature->bytes, sig, sizeof sig))
        return 0;
    EVP_PKEY *key = pq_public(public_key, SIGN_ALG, DSA_PUB);
    EVP_MD_CTX *ctx = EVP_MD_CTX_new();
    int ok =
        key && ctx && EVP_DigestVerifyInit(ctx, NULL, NULL, NULL, key) == 1 &&
        EVP_DigestVerify(ctx, sig, sizeof sig, (const Byte *)msg->bytes, (size_t)msg->len) == 1;
    EVP_MD_CTX_free(ctx);
    EVP_PKEY_free(key);
    ERR_clear_error();
    return ok;
}

/* Derive a separate AES key for every encapsulation. The label and the
 * encapsulation are authenticated as associated data, in this order. */
static int derive_key(const Byte shared[32], Byte key[32]) {
    EVP_PKEY_CTX *ctx = EVP_PKEY_CTX_new_id(EVP_PKEY_HKDF, NULL);
    size_t n = 32;
    int ok = ctx && EVP_PKEY_derive_init(ctx) > 0 &&
             EVP_PKEY_CTX_set_hkdf_md(ctx, EVP_sha256()) > 0 &&
             EVP_PKEY_CTX_set1_hkdf_key(ctx, shared, 32) > 0 &&
             EVP_PKEY_CTX_add1_hkdf_info(ctx, (const Byte *)KDF_LABEL, sizeof(KDF_LABEL) - 1) > 0 &&
             EVP_PKEY_derive(ctx, key, &n) > 0 && n == 32;
    EVP_PKEY_CTX_free(ctx);
    return ok;
}

static int gcm(int sealing, Byte *packet, const Byte *in, int n, Byte *out, const Byte *key) {
    EVP_CIPHER_CTX *ctx = EVP_CIPHER_CTX_new();
    Byte *nonce = packet + KEM_CT, *tag = nonce + NONCE_LEN + n;
    int written = 0, last = 0;
    int ok = ctx && EVP_CipherInit_ex(ctx, EVP_aes_256_gcm(), NULL, key, nonce, sealing) == 1 &&
             EVP_CipherUpdate(ctx, NULL, &written, (const Byte *)KDF_LABEL,
                              sizeof(KDF_LABEL) - 1) == 1 &&
             EVP_CipherUpdate(ctx, NULL, &written, packet, KEM_CT) == 1 &&
             EVP_CipherUpdate(ctx, out, &written, in, n) == 1 && written == n &&
             (sealing || EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_SET_TAG, TAG_LEN, tag) == 1) &&
             EVP_CipherFinal_ex(ctx, out + written, &last) == 1 && last == 0 &&
             (!sealing || EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_GET_TAG, TAG_LEN, tag) == 1);
    EVP_CIPHER_CTX_free(ctx);
    return ok;
}

static Obj *pq_encrypt(Obj *msg, Obj *public_key) {
    if (msg->len > MAX_MESSAGE)
        fail("message exceeds 16 MiB");
    EVP_PKEY *pub = pq_public(public_key, KEM_ALG, KEM_PUB);
    if (!pub)
        fail("invalid ML-KEM-768 public key");
    EVP_PKEY_CTX *ctx = EVP_PKEY_CTX_new_from_pkey(NULL, pub, NULL);
    Byte shared[32] = {0}, key[32] = {0};
    size_t enc_len = KEM_CT, secret_len = sizeof shared, total = (size_t)msg->len + OVERHEAD;
    Byte *packet = grow(NULL, total);
    int ok =
        ctx && EVP_PKEY_encapsulate_init(ctx, NULL) == 1 &&
        EVP_PKEY_encapsulate(ctx, packet, &enc_len, shared, &secret_len) == 1 &&
        enc_len == KEM_CT && secret_len == sizeof shared &&
        RAND_bytes(packet + KEM_CT, NONCE_LEN) == 1 && derive_key(shared, key) &&
        gcm(1, packet, (const Byte *)msg->bytes, (int)msg->len, packet + KEM_CT + NONCE_LEN, key);
    OPENSSL_cleanse(shared, sizeof shared);
    OPENSSL_cleanse(key, sizeof key);
    EVP_PKEY_CTX_free(ctx);
    EVP_PKEY_free(pub);
    if (!ok) {
        free(packet);
        fail("encryption failed");
    }
    Obj *result = hex_text(ENVELOPE_PREFIX, packet, total);
    free(packet);
    return result;
}

static Obj *pq_decrypt(Obj *envelope, Obj *private_key) {
    EVP_PKEY *priv = pq_private(private_key, KEM_ALG);
    long long digits = envelope->len - PREFIX_LEN;
    if (digits < 2 * OVERHEAD || digits > 2 * (MAX_MESSAGE + OVERHEAD) || digits % 2 ||
        memcmp(envelope->bytes, ENVELOPE_PREFIX, PREFIX_LEN))
        fail("decryption failed");
    size_t size = (size_t)digits / 2, n = size - OVERHEAD;
    Byte *packet = grow(NULL, size), *plain = grow(NULL, n + EVP_MAX_BLOCK_LENGTH);
    Byte shared[32] = {0}, key[32] = {0};
    size_t secret_len = sizeof shared;
    EVP_PKEY_CTX *ctx = EVP_PKEY_CTX_new_from_pkey(NULL, priv, NULL);
    int ok = unhex(envelope->bytes + PREFIX_LEN, packet, size) && ctx &&
             EVP_PKEY_decapsulate_init(ctx, NULL) == 1 &&
             EVP_PKEY_decapsulate(ctx, shared, &secret_len, packet, KEM_CT) == 1 &&
             secret_len == sizeof shared && derive_key(shared, key) &&
             gcm(0, packet, packet + KEM_CT + NONCE_LEN, (int)n, plain, key);
    EVP_PKEY_CTX_free(ctx);
    OPENSSL_cleanse(shared, sizeof shared);
    OPENSSL_cleanse(key, sizeof key);
    Obj *result = ok ? text_new((const char *)plain, (long long)n) : NULL;
    OPENSSL_cleanse(plain, n);
    free(plain);
    free(packet);
    if (!ok)
        fail("decryption failed");
    return result;
}
