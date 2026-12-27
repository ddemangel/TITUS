"""Instrument the SQLite handle lifecycle using SQLite's own counters."""

import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

NATIVE = Path(__file__).resolve().parents[1] / "titus/native"
sys.path.insert(0, str(NATIVE.parents[1]))
from titus.compiler import native_libraries  # noqa: E402

PROBE = r"""
#include <assert.h>
#include "runtime.c"
#include "sql.c"
#ifndef SQLITE_VERSION
typedef long long sqlite3_int64;
sqlite3_stmt *sqlite3_next_stmt(sqlite3 *, sqlite3_stmt *);
int sqlite3_stmt_busy(sqlite3_stmt *);
int sqlite3_initialize(void);
int sqlite3_shutdown(void);
sqlite3_int64 sqlite3_memory_used(void);
char *sqlite3_expanded_sql(sqlite3_stmt *);
void sqlite3_free(void *);
#endif

static int handles(sqlite3 *db) {
    sqlite3_stmt *s = NULL;
    int count = 0;
    while ((s = sqlite3_next_stmt(db, s)) != NULL) {
        assert(!sqlite3_stmt_busy(s));
        ++count;
    }
    return count;
}

int main(void) {
    assert(sqlite3_initialize() == SQLITE_OK);
    sqlite3_int64 initial = sqlite3_memory_used();
    static const char *insert = "INSERT INTO t VALUES (?)";
    for (int round = 0; round < 3; round++) {
        long long id = db_open(":memory:");
        sqlite3 *conn = dbs[id].con;
        sqlite3_stmt *q = sql_prepare(id, "CREATE TABLE t(v INTEGER)");
        assert(!sql_step(id, q));
        sql_done(q);
        assert(handles(conn) == 0);
        for (int i = 0; i < 1000; i++) {
            q = sql_prepare(id, insert);
            bind_int(q, 1, i);
            assert(!sql_step(id, q));
            sql_done(q);
        }
        assert(handles(conn) == 1 && dml_count == 1);
        q = sql_prepare(id, insert);
        char *expanded = sqlite3_expanded_sql(q);
        assert(expanded && strstr(expanded, "(NULL)"));
        sqlite3_free(expanded);
        sql_done(q);
        q = sql_prepare(id, "SELECT count(*) FROM t");
        assert(sql_step(id,q) && col_int(q, 0) == 1000 && !sql_step(id,q));
        sql_done(q);
        assert(handles(conn) == 1);
        once_internal = true;
        q = sql_prepare(id, insert);
        assert(q != dml[0].stmt);
        sql_done(q);
        once_internal = false;
        assert(handles(conn) == 1);
        char commands[40][64];
        for (int j=0; j<40; j++) {
            snprintf(commands[j], sizeof commands[j], "DELETE FROM t WHERE v=%d", j);
            q = sql_prepare(id, commands[j]);
            assert(!sql_step(id,q));
            sql_done(q);
        }
        assert(handles(conn) == 32 && dml_count == 32);
        db_close_all();
        assert(!dml_count && !ndbs);
        assert(sqlite3_memory_used() == initial);
    }
    assert(sqlite3_shutdown() == SQLITE_OK);
    puts("PASS SQLite: 3 cycles, 1 cached insert, cleared bindings, reads and receipts excluded, 32 handles max, memory back at baseline");
    return 0;
}
"""

with tempfile.TemporaryDirectory() as work:
    src = Path(work) / "probe.c"
    out = src.with_suffix("")
    src.write_text(PROBE, encoding="utf-8")
    subprocess.run(
        [
            *shlex.split(os.environ.get("CC", "cc")),
            "-std=c11",
            "-I",
            NATIVE,
            src,
            *native_libraries({"sql"}, "openssl"),
            "-o",
            out,
        ],
        check=True,
    )
    subprocess.run([out], check=True)
