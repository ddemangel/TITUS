// Local browser example. Replay all actions in the same transaction order
// as titus/apps/shop/counter.titus, using one new key pair per replay.
import { ml_dsa65 } from "@noble/post-quantum/ml-dsa.js"
import initSqlJs from "sql.js"
import wasmBinary from "sql.js/dist/sql-wasm-browser.wasm"
const engine = initSqlJs({wasmBinary})
const encoder = new TextEncoder()
function checkout(db, {sku,qty,actions}) {
  if (!["A5","B2"].includes(sku) || !Number.isInteger(qty) || qty < 1 || qty > 3 ||
      !Array.isArray(actions) || actions[0] !== "send" || actions.length > 16 ||
      actions.some(action => !["send","edit"].includes(action))) throw Error("Commande invalide")
  db.run("CREATE TABLE products(sku TEXT PRIMARY KEY, cents INTEGER, units INTEGER)")
  db.run("INSERT INTO products VALUES ('A5',650,10),('B2',180,15)")
  db.run("CREATE TABLE orders(id TEXT PRIMARY KEY, sku TEXT, qty INTEGER, total INTEGER)")
  const id = "WEB-42"
  const bytes = count => encoder.encode([id,sku,count].join("|"))
  const keys = ml_dsa65.keygen()
  const proof = ml_dsa65.sign(bytes(qty),keys.secretKey)
  keys.secretKey.fill(0)
  const out = actions.map(action => {
    const count = action === "edit" ? qty+1 : qty
    if (!ml_dsa65.verify(proof,bytes(count),keys.publicKey)) return "invalid"
    db.run("BEGIN")
    try {
      db.run("INSERT OR IGNORE INTO orders SELECT ?,sku,?,cents*? FROM products WHERE sku=? AND units>=?",[id,count,count,sku,count])
      if (db.getRowsModified() === 0) {
        db.run("ROLLBACK")
        return db.exec("SELECT id FROM orders WHERE id=?", [id]).length ? "replay" : "rejected"
      }
      db.run("UPDATE products SET units=units-? WHERE sku=? AND units>=?",[count,sku,count])
      if (db.getRowsModified() !== 1) throw Error("Stock incohérent")
      db.run("COMMIT")
      return "applied"
    } catch (e) { db.run("ROLLBACK"); throw e }
  })
  const stock = db.exec("SELECT units FROM products ORDER BY sku")[0].values
  const sales = db.exec("SELECT COUNT(*),coalesce(sum(total),0) FROM orders")[0].values[0]
  return [...out,...stock.flat(),...sales].join("\n")
}
self.onmessage = async ({data}) => {
  try {
    const SQL=await engine
    if (data.init) return self.postMessage({ready:true})
    const db=new SQL.Database()
    try { self.postMessage({out:checkout(db,data)}) }
    finally { db.close() }
  } catch (e) { self.postMessage({error:e.message}) }
}
