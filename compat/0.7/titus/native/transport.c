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
