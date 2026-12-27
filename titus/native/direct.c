/* Fixed ABI for TITUS assembly. No part of a user's program is inserted here.
 * Each argument or return value occupies one integer register on LP64 targets. */
#define _POSIX_C_SOURCE 200809L
#include "runtime.c"
#ifdef TITUS_USES_PACK
#include "pack.c"
Obj *tt_pack_text(Obj *data) { return pack_text(data); }
Obj *tt_unpack_text(Obj *data) { return unpack_text(data); }
#endif
#ifdef TITUS_USES_RANGE
#include "range.c"
long long tt_sum_range(long long lo, long long hi) { return sum_range(lo, hi); }
#endif
#ifdef TITUS_USES_SQL
#include "sql.c"
#endif
#ifdef TITUS_USES_CRYPTO
#include "transport.c"
#ifdef TITUS_RUSTCRYPTO
#include "rustcrypto.c"
#else
#include "crypto.c"
#endif
#endif
#ifdef TITUS_USES_KEYS
#include "keys.c"
#endif
#ifdef TITUS_USES_ONCE
#include "once.c"
#endif

typedef uintptr_t Word;
typedef long long Int;
_Static_assert(sizeof(Word) == 8 && sizeof(Int) == 8, "TITUS direct requires a 64-bit target");

/* A frame holds a saved line followed by zeroed slots. Object slots come first.
 * Arguments live in the caller until the callee has retained its own copies. */
Word *tt_enter(size_t count) {
    if (++depth > 513) /* includes the entry function */
        fail("too much recursion");
    Word *base = calloc(count + 1, sizeof(Word));
    if (!base)
        fail("out of memory");
    base[0] = (Word)current_line;
    return base + 1;
}
Word tt_leave(Word *slots, size_t objects, Word result, Int object_result) {
    if (object_result)
        retain((Obj *)result);
    for (size_t i = 0; i < objects; ++i)
        release((Obj *)slots[i]);
    current_line = (int)slots[-1];
    free(slots - 1);
    --depth;
    return result;
}
void tt_own(Word *slot, Obj *obj) {
    release((Obj *)*slot);
    *slot = (Word)obj;
}
void tt_share(Word *slot, Obj *obj) { tt_own(slot, retain(obj)); }
void tt_line(Int line) { current_line = (int)line; }
void tt_overflow(void) { fail("number too large"); }
void tt_ensure(Int ok, Obj *msg) {
    if (!ok)
        fail(msg->bytes);
}

Obj *tt_literal(const char *text, Int bytes) { return text_new(text, bytes); }
Obj *tt_concat(Obj *a, Obj *b) { return concat(a, b); }
Int tt_same(Obj *a, Obj *b) { return same(a, b); }
Int tt_length(Obj *a) { return length(a); }
Int tt_sum_ints(Obj *a) { return sum_ints(a); }
Obj *tt_to_text(Int n) { return to_text(n); }
Obj *tt_bool_text(Int b) { return bool_text(b); }
Obj *tt_list_text(Obj *l) { return list_text(l); }
void tt_print_text(Obj *t) { print_text(t); }
void tt_write_text(Obj *t) { write_text(t); }
void tt_space(void) { putchar(' '); }
void tt_newline(void) { putchar(10); }

Obj *tt_new_list(void) { return new_obj(INTS); }
Obj *tt_new_record(void) { return new_obj(RECORD); }
void tt_push_int(Obj *o, Int n) { push_int(o, n); }
void tt_push_obj(Obj *o, Obj *v) { push_obj(o, v); }
void tt_add_int(Obj *o, Int n) { add_int(o, n); }
void tt_add_obj(Obj *o, Obj *v) { add_obj(o, v); }
void tt_set_int(Obj *o, Int i, Int n) { o->items[i].i = n; }
void tt_set_obj(Obj *o, Int i, Obj *v) { set_obj(o, (int)i, v); }
Int tt_get_int(Obj *o, Int i) { return at(o, i).i; }
Obj *tt_get_obj(Obj *o, Int i) { return at(o, i).o; }

#ifdef TITUS_USES_SQL
Int tt_db_open(const char *path) { return db_open(path); }
sqlite3_stmt *tt_sql_prepare(Int db, const char *sql) { return sql_prepare(db, sql); }
void tt_check_count(sqlite3_stmt *s, Int n) {
    if (sqlite3_column_count(s) != n)
        fail("SQL result schema changed");
}
void tt_check_column(sqlite3_stmt *s, Int i, const char *name) { check_column(s, (int)i, name); }
void tt_bind_int(sqlite3_stmt *s, Int i, Int n) { bind_int(s, (int)i, n); }
void tt_bind_text(sqlite3_stmt *s, Int i, Obj *text) { bind_text(s, (int)i, text); }
Int tt_sql_step(Int db, sqlite3_stmt *s) { return sql_step(db, s); }
void tt_sql_finish(sqlite3_stmt *s) { sql_done(s); }
void tt_col_int(Obj *r, sqlite3_stmt *s, Int i) { add_int(r, col_int(s, (int)i)); }
void tt_col_text(Obj *r, sqlite3_stmt *s, Int i) {
    Obj *text = col_text(s, (int)i);
    add_obj(r, text);
    release(text);
}
void tt_row(Obj *rows, Obj *row) {
    push_obj(rows, row);
    release(row);
}
#endif

#ifdef TITUS_USES_ONCE
EVP_MD_CTX *tt_once_hash_new(void) { return once_hash_new(); }
void tt_once_query(EVP_MD_CTX *ctx, const char *sql, size_t bytes) {
    once_frame(ctx, 'Q', sql, bytes);
}
void tt_once_int(EVP_MD_CTX *ctx, Int n) { once_int(ctx, n); }
void tt_once_text(EVP_MD_CTX *ctx, Obj *text) { once_text(ctx, text); }
Int tt_once_begin(Int db, Obj *scope, Obj *request, EVP_MD_CTX *ctx) {
    return once_begin(db, scope, request, ctx);
}
Int tt_once_check(Int db, Int capture) {
    if (capture && sqlite3_changes(dbs[db].con) == 0) {
        once_abort();
        return 0;
    }
    once_check(db);
    return 1;
}
void tt_once_commit(void) { once_commit(); }
#endif

#ifdef TITUS_USES_CRYPTO
Obj *tt_pq_generate(Int kem) { return pq_generate(kem ? KEM_ALG : SIGN_ALG); }
Obj *tt_pq_sign(Obj *m, Obj *key) { return pq_sign(m, key); }
Int tt_pq_verify(Obj *m, Obj *sig, Obj *key) { return pq_verify(m, sig, key); }
Obj *tt_pq_encrypt(Obj *m, Obj *key) { return pq_encrypt(m, key); }
Obj *tt_pq_decrypt(Obj *box, Obj *key) { return pq_decrypt(box, key); }
#endif
#ifdef TITUS_USES_KEYS
Int tt_pq_save(const char *path, Obj *key) { return pq_save(path, key); }
Obj *tt_pq_load(const char *path, Int kem) { return pq_load(path, kem ? KEM_ALG : SIGN_ALG); }
#endif

extern Word titus_entry(const Word *args);
int main(void) {
#ifdef TITUS_USES_KEYS
    OSSL_PROVIDER *provider = key_provider();
#endif
    titus_entry(NULL);
#ifdef TITUS_USES_KEYS
    OSSL_PROVIDER_unload(provider);
#endif
#ifdef TITUS_USES_SQL
    db_close_all();
#endif
    if (live_objects || depth)
        fail("internal reference leak");
    return 0;
}
