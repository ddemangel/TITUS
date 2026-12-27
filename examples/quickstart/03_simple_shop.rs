use titus_port::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut access = Access::default();
    access.allow("database", ":memory:")?;
    let db = access.database(":memory:")?;
    sql(&db, "CREATE TABLE catalog (sku TEXT PRIMARY KEY, label TEXT, cents INTEGER)", &[])?;
    let label = "Carnet d'été";
    let cents: i64 = 650i64;
    sql(&db, "INSERT INTO catalog VALUES ('A5', ?, ?)", &[val(&label), val(&cents)])?;
    let products = sql(&db, "SELECT sku, label, cents FROM catalog WHERE label = ?", &[val(&label)])?;
    println!("{}", field(&products[0], "label")?);
    println!("{}", field(&products[0], "cents")?);
    Ok(())
}
