/* Exercise native frame ownership, fallbacks and guard storage in one process. */
#include "../runtime/rt.c"
#include <assert.h>

static void reject_unchecked_sql(N db, Obj *query) {
    if (setjmp(guard_target)) {
        discard_guard();
        assert(!pending && strstr(caught,"checked SQL template"));
        release(r_zError());
        return;
    }
    guard_active = true;
    r_zStmt(db, query);
    abort();
}

static void check_sql_ownership(void) {
    Obj *create = rt_string("CREATE TABLE items(label TEXT)");
    Obj *insert = rt_string("INSERT INTO items VALUES (?)");
    release(r_zSchema(create, 1));
    release(r_zSchema(insert, 0));
    r_zClear();
    Obj *path = rt_string(":memory:");
    N db = r_database(path);
    release(path);
    r_zStmt(db, create);
    rt_execute(db);
    release(create);
    Obj *copy = rt_string(insert->bytes);
    reject_unchecked_sql(db, copy);
    release(copy);
    insert->bytes[0] = 'i';
    reject_unchecked_sql(db, insert);
    insert->bytes[0] = 'I';
    Obj *label = rt_string("l'été ? 東京");
    r_zStmt(db, insert);
    rt_bind_o(1, label);
    rt_execute(db);
    assert(sqlite3_changes(dbs[db].con) == 1);
    release(label);
    release(insert);
    puts("VM accepts only the original checked SQL template");
}
static void check_statement_cache(void) {
    /* Keep a live cursor open across two complete cache rotations. */
    N db = 0;
    sqlite3_stmt *held = sql_prepare(db, "SELECT label FROM items");
    assert(sql_step(db, held));
    char query[96];
    for (int i = 0; i < 2 * DML_CAPACITY; i++) {
        snprintf(query, sizeof query, "SELECT ? + %d", i);
        sqlite3_stmt *st = sql_prepare(db, query);
        bind_int(st, 1, 200);
        assert(sql_step(db, st) && col_int(st, 0) == 200+i);
        sql_done(st);
    }
    assert(dml_count == DML_CAPACITY && !sql_step(db, held));
    sql_done(held);
    sqlite3_stmt *last = sql_prepare(db, query);
    assert(sql_step(db, last) && sqlite3_column_type(last, 0) != SQLITE_INTEGER);
    sql_done(last);
    assert(sql_prepare(db, query) == last);
    bind_int(last, 1, -3);
    assert(sql_step(db, last) && col_int(last, 0) == 2*DML_CAPACITY-4);
    sql_done(last);
    sqlite3_stmt *active[DML_CAPACITY];
    for (int i=0; i<DML_CAPACITY; ++i) active[i] = sql_prepare(db, "SELECT 12");
    sqlite3_stmt *extra = sql_prepare(db, "SELECT 99");
    assert(sql_step(db, extra) && col_int(extra, 0) == 99);
    sql_done(extra);
    for (int i=0; i<DML_CAPACITY; ++i) {
        assert(sql_step(db, active[i]) && col_int(active[i], 0) == 12);
        sql_done(active[i]);
    }
    puts("SQL cache eviction, cleared bindings and busy cursors passed");
}

static void check_reductions(void) {
    Obj *xs = rt_range(0,32), *alias = retain(xs);
    assert(rt_sum(xs) == 496 && rt_sum(alias) == 496);
    rt_set_i(alias, 0, 10);
    assert(rt_sum(xs) == 506);
    assert(r_zSafeSquares(xs) == 10516 && r_zSafeSquares(alias) == 10516);
    rt_push_i(alias, -10);
    assert(r_zSafeSquares(xs) == 10616 && rt_sum(xs) == 496);
    rt_set_i(xs, 0, 3037000500LL);
    assert(rt_sum(xs) == 3037000986LL);
    for (int i=0; i<2; ++i) {
        assert(r_zSafeSquares(alias) == 0 && r_zFailed(1));
        release(r_zError());
        assert(rt_sum(xs) == 3037000986LL);
    }
    rt_set_i(alias, 0, 0);
    assert(r_zSafeSquares(xs) == 10516);
    release(alias);
    release(xs);
    puts("Reduction reuse, alias invalidation and overflow recovery passed");
}

static void check_ranges(void) {
    for (N size=0; size<=65; ++size) {
        N starts[] = {LLONG_MIN, -31, 0, LLONG_MAX-size};
        for (int j=0; j<4; ++j) {
            N lo=starts[j];
            Obj *xs=rt_range(lo,lo+size);
            assert(xs->len==size);
            for (N i=0; i<size; ++i) assert(rt_get_i(xs,i)==lo+i);
            release(xs);
        }
    }
    puts("Integer range endpoints and tails passed");
}

int main(int argc,char **argv){
    rt_start(argc,argv);
    /* Public transport data. Compare every byte, tail and invalid symbol
       against scalar conversion, even at unaligned prefix offsets. */
    Byte raw[289],decoded[290];
    for(size_t i=0;i<sizeof raw;i++)raw[i]=(Byte)i;
    for(size_t n=0;n<=sizeof raw;n++){
        Obj *hex=hex_text("titus1.",raw,n);
        char *data=hex->bytes+7;
        assert(hex->len==(N)(7+2*n) && !data[2*n]);
        for(size_t i=0;i<n;i++){
            assert(nibble(data[2*i])==(raw[i]>>4));
            assert(nibble(data[2*i+1])==(raw[i]&15));
        }
        assert(unhex(data,decoded+1,n) && !memcmp(raw,decoded+1,n));
        release(hex);
    }
    char valid[66];
    memset(valid,'0',sizeof valid);
    for(size_t i=0;i<sizeof valid;i++){
        for(int ch=0;ch<256;ch++){
            valid[i]=(char)ch;
            assert(unhex(valid,decoded,sizeof valid/2)==(nibble((char)ch)>=0));
        }
        valid[i]='0';
    }
    puts("Transport byte, alignment, length and alphabet parity passed");
    for(int count=0;count<200;count++){
        N *parent=rt_frame(10);
        assert(frame_top==12 && parent[0]==0);
        parent[0]=555;
        N *big=rt_frame(5100);
        assert(frame_top==12&&big[5100]==0);
        big[5000]=3;
        N *nested=rt_frame(4082);
        assert(frame_top==FRAME_WORDS);
        N *last=rt_frame(0);
        rt_finish(last,"",0);
        assert(rt_finish(nested,"",20)==20);
        assert(frame_top==12&&big[5000]==3);
        rt_finish(big,"",0);
        assert(parent[0]==555);
        rt_finish(parent,"",0);
        assert(frame_top==0&&depth==0);
    }
    for(volatile int attempt=0;attempt<50;attempt++){
        if(setjmp(guard_target)){
            discard_guard();
            assert(!guard_active&&used_slots==0&&tracked==NULL&&live_objects==0);
            release(r_zError());
            continue;
        }
        guard_active=true;
        for(int i=0;i<100;i++){
            Obj *p=rt_string("scratch");
            if(i%3==0)release(p);
        }
        assert(used_slots==100&&tracked!=local_tracking);
        fail("test rollback");
    }
    check_reductions();
    check_ranges();
    check_sql_ownership();
    check_statement_cache();
    rt_close();
    puts("Native frame arena, heap fallback and guarded spill passed");
    return 0;
}
