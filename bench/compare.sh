#!/bin/sh
# Optional external comparison. Only the temporary directory holds .rs and .py files.
# Run from the repository root or the unpacked Linux kit. Output is TSV.
set -eu
t=${TITUS_TEST_CLI:-"$PWD/bin/titus"}
d=$(mktemp -d)
trap 'rm -rf "$d"' EXIT
cp bench/find.titus "$d/find.titus"
cat > "$d/cart.titus" <<'END'
quantities = [2, 1]
cents = [650, 180]
print dot(quantities, cents)
END
cat > "$d/cart.py" <<'END'
quantities = [2, 1]
cents = [650, 180]
print(sum(q * p for q, p in zip(quantities, cents, strict=True)))
END
cat > "$d/cart.rs" <<'END'
fn main() {
    let quantities = [2_i64, 1];
    let cents = [650_i64, 180];
    let total: i64 = quantities.iter().zip(cents).map(|(q, p)| q * p).sum();
    println!("{total}");
}
END
cat > "$d/energy.titus" <<'END'
samples = range(-500000, 500000)
print sum_squares(samples)
END
cat > "$d/energy.py" <<'END'
samples = list(range(-500000, 500000))
print(sum(x * x for x in samples))
END
cat > "$d/energy.rs" <<'END'
fn main() {
    let samples: Vec<i64> = (-500000..500000).collect();
    let energy: i64 = samples.iter().map(|x| x * x).sum();
    println!("{energy}");
}
END
cat > "$d/find.py" <<'END'
import sqlite3

db = sqlite3.connect(":memory:", isolation_level=None)
db.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, price INTEGER)")
db.execute("INSERT INTO products VALUES (7, 650)")
total = 0
product_id = 7
cursor = db.cursor()
for _ in range(50000):
    cursor.execute("SELECT price FROM products WHERE id = ?", (product_id,))
    total += cursor.fetchone()[0]
print(total)
db.close()
END
cat > "$d/find.rs" <<'END'
use rusqlite::{Connection, Result};

fn main() -> Result<()> {
    let db = Connection::open_in_memory()?;
    db.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, price INTEGER)", [])?;
    db.execute("INSERT INTO products VALUES (7, 650)", [])?;
    let mut total = 0_i64;
    let product_id = 7;
    let mut query = db.prepare("SELECT price FROM products WHERE id = ?")?;
    for _ in 0..50000 {
        total += query.query_row([product_id], |row| row.get::<_, i64>(0))?;
    }
    println!("{total}");
    Ok(())
}
END
cat > "$d/Cargo.toml" <<'END'
[package]
name = "lookup"
version = "0.1.0"
edition = "2021"
[[bin]]
name = "find-rust"
path = "find.rs"
[dependencies]
rusqlite = "=0.29.0"
[profile.release]
overflow-checks = true
END

"$t" --version >&2
for case_name in cart energy find; do
    "$t" build "$d/$case_name.titus" -o "$d/$case_name-titus"
done
cd "$d"
python3 --version >&2
rustc --version >&2
cargo --version >&2
for case_name in cart energy; do
    rustc --edition 2021 -O -C overflow-checks=yes "$case_name.rs" -o "$case_name-rust"
done
# Debian 13 packages supply all crate sources locally.
mkdir .cargo
cat > .cargo/config.toml <<'END'
[source.crates-io]
replace-with = "debian"
[source.debian]
directory = "/usr/share/cargo/registry"
END
cargo build --offline --release --quiet
cp target/release/find-rust .
python3 - <<'PY'
import random, sqlite3, statistics, subprocess, sys, time
from pathlib import Path

print("SQLite", sqlite3.sqlite_version, file=sys.stderr)
print("case\ttrial\tposition\tlanguage\tlines\telapsed_ns")
rng = random.Random(1500)
for name, answer in [('cart', 1480), ('energy', 83333333333500000), ('find', 32500000)]:
    variants = {'TITUS': ('titus', ['./'+name+'-titus']),
                'Python': ('py', [sys.executable, name+'.py']),
                'Rust': ('rs', ['./'+name+'-rust'])}
    samples = {language: [] for language in variants}
    sizes = {k: sum(bool(s.strip()) for s in Path(name+'.'+v[0]).read_text().splitlines())
             for k, v in variants.items()}
    for trial in range(-1, 32):
        order = list(variants)
        rng.shuffle(order)
        for position, language in enumerate(order, 1):
            cmd = variants[language][1]
            start = time.perf_counter_ns()
            actual = subprocess.check_output(cmd)
            elapsed = time.perf_counter_ns() - start
            if actual != f'{answer}\n'.encode():
                raise SystemExit(f'Wrong output for {name} {language}: {actual!r}')
            if trial > 0:
                samples[language].append(elapsed)
                print(name, trial, position, language, sizes[language], elapsed, sep='\t')
    for key, times in samples.items():
        print(f'{name} {key} {sizes[key]} LOC {statistics.median(times)/1e6:.3f} ms',
              file=sys.stderr)
PY
