from titus.portable import Access, ensure, field, once, sign, signing_keys, sql, statement, verify

access = Access(__file__)
access.allow("database", ":memory:")
db = access.database(":memory:")
sql(db, "CREATE TABLE stock (sku TEXT PRIMARY KEY, units INTEGER, cents INTEGER)", [])
sql(db, "INSERT INTO stock VALUES ('A5', 10, 650)", [])
sql(db, "CREATE TABLE orders (id TEXT PRIMARY KEY, units INTEGER, total INTEGER)", [])
buyer = signing_keys()
request = "WEB-42"
quantity = 2
message = ((request + "|A5|") + str(quantity))
proof = sign(message, buyer.private)
for attempt in range(1, 4):
    print(attempt)
    if verify(message, proof, buyer.public):
        result = once(db, "web/stock", request, [
            statement("UPDATE stock SET units = units - ? WHERE sku = 'A5' AND ? > 0 AND units >= ?", [quantity, quantity, quantity]),
            statement("INSERT INTO orders SELECT ?, ?, cents * ? FROM stock WHERE sku = 'A5'", [request, quantity, quantity]),
        ], True)
        print(result)
items = sql(db, "SELECT units FROM stock WHERE sku = 'A5'", [])
sales = sql(db, "SELECT total FROM orders", [])
ensure((len(items) == 1), "Missing product")
if ((quantity > 0) and (quantity <= 10)):
    ensure((len(sales) == 1), "Expected exactly one order after all retries")
else:
    ensure((len(sales) == 0), "Invalid quantity must not create an order")
print(field(items[0], "units"))
print(len(sales))
if (len(sales) > 0):
    print(field(sales[0], "total"))
else:
    print(0)
access.close()
