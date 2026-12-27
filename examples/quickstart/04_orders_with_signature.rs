use titus_port::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut access = Access::default();
    access.allow("database", ":memory:")?;
    let db = access.database(":memory:")?;
    sql(&db, "CREATE TABLE stock (sku TEXT PRIMARY KEY, units INTEGER, cents INTEGER)", &[])?;
    sql(&db, "INSERT INTO stock VALUES ('A5', 10, 650)", &[])?;
    sql(&db, "CREATE TABLE orders (id TEXT PRIMARY KEY, units INTEGER, total INTEGER)", &[])?;
    let buyer = signing_keys();
    let request = "WEB-42";
    let quantity: i64 = 2i64;
    let message = join(&join(&request, &"|A5|"), &text(&quantity));
    let proof = sign(&message, &buyer.private)?;
    for attempt in 1i64..4i64 {
        println!("{}", attempt);
        if verify(&message, &proof, &buyer.public)? {
            let result = once(&db, &"web/stock", &request, &[
                statement("UPDATE stock SET units = units - ? WHERE sku = 'A5' AND ? > 0 AND units >= ?", &[val(&quantity), val(&quantity), val(&quantity)]),
                statement("INSERT INTO orders SELECT ?, ?, cents * ? FROM stock WHERE sku = 'A5'", &[val(&request), val(&quantity), val(&quantity)]),
            ], true)?;
            println!("{}", result);
        }
    }
    let items = sql(&db, "SELECT units FROM stock WHERE sku = 'A5'", &[])?;
    let sales = sql(&db, "SELECT total FROM orders", &[])?;
    ensure(count(&items) == 1i64, "Missing product")?;
    if (quantity > 0i64) && (quantity <= 10i64) {
        ensure(count(&sales) == 1i64, "Expected exactly one order after all retries")?;
    } else {
        ensure(count(&sales) == 0i64, "Invalid quantity must not create an order")?;
    }
    println!("{}", field(&items[0], "units")?);
    println!("{}", count(&sales));
    if count(&sales) > 0i64 {
        println!("{}", field(&sales[0], "total")?);
    } else {
        println!("{}", 0i64);
    }
    Ok(())
}
