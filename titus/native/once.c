/* Local SQLite receipts. Keep the byte framing identical to sql._fingerprint. */
#ifndef TITUS_DESKTOP
#include <openssl/evp.h>
#endif

static EVP_MD_CTX *once_hash_new(void) {
    EVP_MD_CTX *ctx = EVP_MD_CTX_new();
    if (!ctx || EVP_DigestInit_ex(ctx, EVP_sha256(), NULL) != 1)
        fail("cannot initialize receipt digest");
    return ctx;
}
static void once_frame(EVP_MD_CTX *ctx, char tag, const char *value, size_t n) {
    char header[40];
    int length = snprintf(header, sizeof header, "%c%zu:", tag, n);
    if (length <= 0 || (size_t)length >= sizeof header ||
        EVP_DigestUpdate(ctx, header, (size_t)length) != 1 ||
        EVP_DigestUpdate(ctx, value, n) != 1)
        fail("cannot update receipt digest");
}
static void once_text(EVP_MD_CTX *ctx, Obj *value) {
    once_frame(ctx, 'T', value->bytes, (size_t)value->len);
}
static void once_int(EVP_MD_CTX *ctx, long long value) {
    char buffer[32];
    int n = snprintf(buffer, sizeof buffer, "%lld", value);
    once_frame(ctx, 'I', buffer, (size_t)n);
}

/* TITUS native processes execute one thread and cannot nest once blocks. */
static sqlite3 *once_active = NULL;
static void once_abort(void) {
    if (once_active)
        sqlite3_exec(once_active, "ROLLBACK", NULL, NULL, NULL);
    once_active = NULL;
    once_internal = false;
}
static void once_commit(void) {
    if (sqlite3_exec(once_active, "COMMIT", NULL, NULL, NULL) != SQLITE_OK)
        fail(sqlite3_errmsg(once_active));
    once_active = NULL;
}
static void once_check(long long db) {
    if (sqlite3_changes(dbs[db].con) != 1)
        fail("once expected one affected row");
}
static void once_id(Obj *value) {
    if (value->len < 1 || value->len > 256 || memchr(value->bytes, 0, (size_t)value->len))
        fail("once IDs must be 1..256 UTF-8 bytes without NUL");
}
static bool once_begin(long long db, Obj *scope, Obj *request, EVP_MD_CTX *fp) {
    unsigned char digest[EVP_MAX_MD_SIZE];
    unsigned int n;
    char hex[65];
    if (EVP_DigestFinal_ex(fp, digest, &n) != 1 || n != 32)
        fail("cannot finish receipt digest");
    EVP_MD_CTX_free(fp);
    for (unsigned int i = 0; i < n; ++i)
        snprintf(hex + 2 * i, 3, "%02x", (unsigned int)digest[i]);
    once_id(scope);
    once_id(request);
    sqlite3 *con = dbs[db].con;
    if (sqlite3_exec(con, "BEGIN IMMEDIATE", NULL, NULL, NULL) != SQLITE_OK)
        fail(sqlite3_errmsg(con));
    once_active = con;
    once_internal = true;
    if (sqlite3_exec(con, "CREATE TABLE IF NOT EXISTS main.__titus_once_v1 ("
                          "scope TEXT NOT NULL, request TEXT NOT NULL, fingerprint TEXT NOT NULL,"
                          "PRIMARY KEY(scope,request)) WITHOUT ROWID", NULL, NULL, NULL) != SQLITE_OK)
        fail(sqlite3_errmsg(con));
    sqlite3_stmt *s = sql_prepare(db, "SELECT fingerprint FROM main.__titus_once_v1 "
                                    "WHERE scope=? AND request=?");
    bind_text(s, 1, scope);
    bind_text(s, 2, request);
    bool found = sql_step(db, s);
    if (found) {
        const unsigned char *old = sqlite3_column_text(s, 0);
        bool match = old && sqlite3_column_bytes(s, 0) == 64 && !memcmp(old, hex, 64);
        sqlite3_finalize(s);
        if (!match)
            fail("once conflict: same ID, different SQL or values");
    } else {
        sqlite3_finalize(s);
        s = sql_prepare(db, "INSERT INTO main.__titus_once_v1(scope,request,fingerprint) "
                            "VALUES(?,?,?)");
        bind_text(s, 1, scope);
        bind_text(s, 2, request);
        if (sqlite3_bind_text(s, 3, hex, 64, SQLITE_TRANSIENT) != SQLITE_OK)
            fail("cannot bind receipt");
        sql_step(db, s);
        sqlite3_finalize(s);
    }
    once_internal = false;
    if (found)
        once_commit();
    return !found;
}
