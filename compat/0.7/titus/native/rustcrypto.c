/* Ephemeral, opaque keys. This opt-in build uses the same public TITUS format.
 * The provider never receives SQL text, file paths or environment variables. */
extern void *tc_generate(int kem, Byte *out, size_t capacity, void **cache);
extern void tc_free(void *);
extern int tc_sign(const void *, const Byte *, size_t, Byte *, size_t);
extern int tc_verify(const void *, const Byte *, const Byte *, size_t, const Byte *);
extern int tc_encrypt(const Byte *, const Byte *, size_t, Byte *, size_t);
extern int tc_decrypt(const void *, const Byte *, size_t, Byte *, size_t);

static void *key_handle(Obj *key) {
    if (!key || key->kind != PRIVATE_KEY || !key->opaque)
        fail("expected a matching private key");
    return key->opaque;
}
static Obj *pq_generate(const char *alg) {
    Byte raw[DSA_PUB];
    int kem = !strcmp(alg, KEM_ALG);
    size_t size = kem ? KEM_PUB : DSA_PUB;
    void *cached = NULL;
    void *handle = tc_generate(kem, raw, size, &cached);
    if (!handle)
        fail("key generation failed");
    Obj *out = new_obj(RECORD), *priv = new_obj(PRIVATE_KEY), *pub = hex_text("", raw, size);
    priv->opaque = handle;
    priv->destroy = tc_free;
    pub->opaque = cached;
    if (cached) pub->destroy = tc_free;
    add_obj(out, priv);
    add_obj(out, pub);
    release(priv);
    release(pub);
    return out;
}
static Obj *pq_sign(Obj *msg, Obj *key) {
    Byte sig[SIG_LEN];
    if (msg->len > MAX_MESSAGE)
        fail("message exceeds 16 MiB");
    if (tc_sign(key_handle(key), (Byte *)msg->bytes, msg->len, sig, sizeof sig) != 1)
        fail("signature failed");
    return hex_text("", sig, sizeof sig);
}
static long long pq_verify(Obj *msg, Obj *signature, Obj *public_key) {
    Byte sig[SIG_LEN], pk[DSA_PUB];
    if (msg->len > MAX_MESSAGE)
        fail("message exceeds 16 MiB");
    if (signature->len != 2 * SIG_LEN || public_key->len != 2 * DSA_PUB ||
        !unhex(signature->bytes, sig, SIG_LEN) || !unhex(public_key->bytes, pk, DSA_PUB))
        return 0;
    return tc_verify(public_key->opaque, pk, (Byte *)msg->bytes, msg->len, sig) == 1;
}
static Obj *pq_encrypt(Obj *msg, Obj *pub) {
    Byte pk[KEM_PUB];
    if (msg->len > MAX_MESSAGE)
        fail("message exceeds 16 MiB");
    if (pub->len != KEM_PUB * 2 || !unhex(pub->bytes, pk, KEM_PUB))
        fail("invalid ML-KEM-768 public key");
    size_t total = msg->len + OVERHEAD;
    Byte *packet = grow(NULL, total);
    int ok = tc_encrypt(pk, (Byte *)msg->bytes, msg->len, packet, total);
    Obj *out = ok == 1 ? hex_text(ENVELOPE_PREFIX, packet, total) : NULL;
    free(packet);
    if (!out)
        fail("encryption failed");
    return out;
}
static Obj *pq_decrypt(Obj *envelope, Obj *key) {
    long long digits = envelope->len - PREFIX_LEN;
    if (digits < 2 * OVERHEAD || digits > 2 * (MAX_MESSAGE + OVERHEAD) || digits % 2 ||
        memcmp(envelope->bytes, ENVELOPE_PREFIX, PREFIX_LEN))
        fail("decryption failed");
    size_t size = (size_t)digits / 2, n = size - OVERHEAD;
    Byte *packet = grow(NULL, size);
    Obj *out = new_obj(TEXT);
    out->bytes = grow(NULL, n + 1);
    int ok = unhex(envelope->bytes + PREFIX_LEN, packet, size) &&
             tc_decrypt(key_handle(key), packet, size, (Byte *)out->bytes, n) == 1;
    free(packet);
    if (!ok) {
        release(out);
        fail("decryption failed");
    }
    out->bytes[n] = 0;
    out->len = (long long)n;
    return out;
}
