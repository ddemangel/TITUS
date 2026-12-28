from titus.portable import Access, field, sql

access = Access(__file__)
access.allow("database", ":memory:")
db = access.database(":memory:")
sql(db, "CREATE TABLE catalog (sku TEXT PRIMARY KEY, label TEXT, cents INTEGER)", [])
label = "Carnet d'été"
cents = 650
sql(db, "INSERT INTO catalog VALUES ('A5', ?, ?)", [label, cents])
products = sql(db, "SELECT sku, label, cents FROM catalog WHERE label = ?", [label])
print(field(products[0], "label"))
print(field(products[0], "cents"))
access.close()
