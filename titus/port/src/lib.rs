//! Support for the TITUS portable profile. No code evaluation or FFI in this module.
#![forbid(unsafe_code)]
use aes_gcm::{
    Aes256Gcm, KeyInit, Nonce,
    aead::{Aead, Payload},
};
use hkdf::Hkdf;
use ml_dsa::{
    Generate, Keypair, MlDsa65, Signature, SigningKey, Verifier, VerifyingKey,
    signature::RandomizedSigner,
};
use ml_kem::{
    DecapsulationKey768, EncapsulationKey768, KeyExport, MlKem768,
    kem::{Decapsulate, Encapsulate, Kem},
};
use rusqlite::{
    Connection,
    hooks::{AuthAction, AuthContext, Authorization},
    params_from_iter,
    types::Value,
};
use sha2::{Digest, Sha256};
use std::{
    cell::RefCell,
    collections::HashMap,
    rc::Rc,
    sync::{
        Arc,
        atomic::{AtomicBool, Ordering},
    },
};
use zeroize::Zeroizing;
type Outcome<T> = Result<T, Box<dyn std::error::Error>>;
const LIMIT: usize = 16 * 1024 * 1024;
const LABEL: &[u8] = b"TITUS/1:ML-KEM-768+HKDF-SHA256+AES-256-GCM";

pub fn ensure(condition: bool, message: &str) -> Outcome<()> {
    if !condition {
        return Err(message.into());
    }
    Ok(())
}
pub fn join(left: &str, right: &str) -> String {
    format!("{left}{right}")
}
pub fn text<T: std::fmt::Display>(v: &T) -> String {
    v.to_string()
}
pub fn title(v: bool) -> &'static str {
    if v { "True" } else { "False" }
}
pub fn count<T>(v: &[T]) -> i64 {
    v.len() as i64
}
pub fn characters(v: &str) -> i64 {
    v.chars().count() as i64
}

fn hex(data: &[u8]) -> String {
    use std::fmt::Write;
    let mut s = String::with_capacity(data.len() * 2);
    for b in data {
        write!(s, "{b:02x}").expect("write string");
    }
    s
}
fn decode(s: &str) -> Outcome<Vec<u8>> {
    if s.len() % 2 != 0
        || !s
            .bytes()
            .all(|c| c.is_ascii_digit() || (b'a'..=b'f').contains(&c))
    {
        return Err("invalid hex".into());
    }
    Ok((0..s.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&s[i..i + 2], 16))
        .collect::<Result<Vec<_>, _>>()?)
}
fn validate(msg: &str) -> Outcome<()> {
    if msg.len() > LIMIT {
        return Err("message too large".into());
    }
    Ok(())
}
pub struct Pair<T> {
    pub public: String,
    pub private: T,
}
pub struct Author(SigningKey<MlDsa65>);
pub struct Recipient(DecapsulationKey768);
pub fn signing_keys() -> Pair<Author> {
    let sk = SigningKey::<MlDsa65>::generate();
    Pair {
        public: hex(&sk.verifying_key().encode()),
        private: Author(sk),
    }
}
pub fn sign(msg: &str, key: &Author) -> Outcome<String> {
    validate(msg)?;
    let proof = key
        .0
        .expanded_key()
        .try_sign_with_rng(&mut getrandom::SysRng, msg.as_bytes())
        .map_err(|_| "signature failed")?;
    Ok(hex(&proof.encode()))
}
pub fn verify(msg: &str, proof: &str, key: &str) -> Outcome<bool> {
    validate(msg)?;
    if proof.len() != 6618 || key.len() != 3904 {
        return Ok(false);
    }
    let (Ok(pk), Ok(sig)) = (decode(key), decode(proof)) else {
        return Ok(false);
    };
    let pk: [u8; 1952] = pk.try_into().map_err(|_| "invalid public key")?;
    let vk = VerifyingKey::<MlDsa65>::decode(&pk.into());
    let Ok(sig) = Signature::<MlDsa65>::try_from(sig.as_slice()) else {
        return Ok(false);
    };
    Ok(vk.verify(msg.as_bytes(), &sig).is_ok())
}
pub fn encryption_keys() -> Pair<Recipient> {
    let (sk, pk) = MlKem768::generate_keypair();
    Pair {
        public: hex(&pk.to_bytes()),
        private: Recipient(sk),
    }
}
fn cipher(secret: &[u8]) -> Outcome<Aes256Gcm> {
    let mut key = Zeroizing::new([0u8; 32]);
    Hkdf::<Sha256>::new(None, secret)
        .expand(LABEL, key.as_mut())
        .map_err(|_| "key derivation")?;
    Ok(Aes256Gcm::new_from_slice(key.as_ref()).map_err(|_| "invalid key")?)
}
pub fn encrypt(msg: &str, public: &str) -> Outcome<String> {
    validate(msg)?;
    if public.len() != 2368 {
        return Err("invalid key".into());
    }
    let raw: [u8; 1184] = decode(public)?.try_into().map_err(|_| "invalid key")?;
    let key = EncapsulationKey768::new(&raw.into()).map_err(|_| "invalid key")?;
    let (kem, secret) = key.encapsulate();
    let secret = Zeroizing::new(secret);
    let mut iv = [0u8; 12];
    getrandom::fill(&mut iv).map_err(|_| "randomness unavailable")?;
    let aad = [LABEL, kem.as_slice()].concat();
    let sealed = cipher(secret.as_slice())?
        .encrypt(
            Nonce::from_slice(&iv),
            Payload {
                msg: msg.as_bytes(),
                aad: &aad,
            },
        )
        .map_err(|_| "encryption failed")?;
    Ok(format!(
        "titus1.{}",
        hex(&[kem.as_slice(), &iv, &sealed].concat())
    ))
}
pub fn decrypt(packet: &str, key: &Recipient) -> Outcome<String> {
    let raw = packet.strip_prefix("titus1.").ok_or("invalid packet")?;
    if !(2 * 1116..=2 * (LIMIT + 1116)).contains(&raw.len()) {
        return Err("invalid packet".into());
    }
    let data = decode(raw)?;
    let (kem, rest) = data.split_at(1088);
    let (iv, sealed) = rest.split_at(12);
    let secret = Zeroizing::new(
        key.0
            .decapsulate(kem.try_into().map_err(|_| "invalid packet")?),
    );
    let aad = [LABEL, kem].concat();
    let msg = cipher(secret.as_slice())?
        .decrypt(
            Nonce::from_slice(iv),
            Payload {
                msg: sealed,
                aad: &aad,
            },
        )
        .map_err(|_| "decryption failed")?;
    Ok(String::from_utf8(msg)?)
}

#[derive(Default)]
pub struct Access {
    db: Option<Database>,
    memory: bool,
    files: Vec<String>,
}
impl Access {
    pub fn allow(&mut self, kind: &str, name: &str) -> Outcome<()> {
        match (kind, name) {
            ("database", ":memory:") => self.memory = true,
            ("read", s) if !s.is_empty() && s != "." && s != ".." && !s.contains(['/', '\\']) => {
                self.files.push(s.to_string())
            }
            _ => return Err("unsupported portable resource".into()),
        }
        Ok(())
    }
    pub fn file_sha256(&self, name: &str) -> Outcome<String> {
        use std::io::Read;
        if !self.files.iter().any(|f| f == name) {
            return Err("missing read permission".into());
        }
        let p = std::env::current_dir()?.join(name);
        if !p.symlink_metadata()?.is_file() {
            return Err("expected regular file".into());
        }
        let mut bytes = Vec::new();
        std::fs::File::open(p)?
            .take(48 * 1024 * 1024 + 1)
            .read_to_end(&mut bytes)?;
        if bytes.len() > 48 * 1024 * 1024 {
            return Err("file too large".into());
        }
        Ok(hex(&Sha256::digest(bytes)))
    }
    pub fn database(&mut self, name: &str) -> Outcome<Database> {
        if !self.memory || name != ":memory:" {
            return Err("missing database permission".into());
        }
        if let Some(db) = &self.db {
            return Ok(db.clone());
        }
        let mut con = Connection::open_in_memory()?;
        con.execute_batch("PRAGMA trusted_schema=OFF;")?;
        let internal = Arc::new(AtomicBool::new(false));
        let trusted = internal.clone();
        con.authorizer(Some(move |ctx: AuthContext<'_>| {
            use AuthAction::*;
            let denied = match ctx.action {
                Read { table_name, .. }
                | Update { table_name, .. }
                | Delete { table_name }
                | Insert { table_name }
                | DropTable { table_name }
                | CreateTable { table_name } => {
                    !trusted.load(Ordering::Relaxed)
                        && table_name.eq_ignore_ascii_case("__titus_once_v1")
                }
                Attach { .. } | Detach { .. } => true,
                Function { function_name } => function_name.eq_ignore_ascii_case("load_extension"),
                _ => false,
            };
            if denied {
                Authorization::Deny
            } else {
                Authorization::Allow
            }
        }))?;
        let db = Database {
            conn: Rc::new(RefCell::new(con)),
            internal,
        };
        self.db = Some(db.clone());
        Ok(db)
    }
}
#[derive(Clone)]
pub struct Database {
    conn: Rc<RefCell<Connection>>,
    internal: Arc<AtomicBool>,
}
pub trait Parameter {
    fn value(&self) -> Value;
}
impl Parameter for i64 {
    fn value(&self) -> Value {
        Value::Integer(*self)
    }
}
impl Parameter for &str {
    fn value(&self) -> Value {
        Value::Text(self.to_string())
    }
}
impl Parameter for String {
    fn value(&self) -> Value {
        Value::Text(self.clone())
    }
}
pub fn val<T: Parameter>(v: &T) -> Value {
    v.value()
}
type Row = HashMap<String, Value>;
pub fn sql(db: &Database, query: &str, args: &[Value]) -> Outcome<Vec<Row>> {
    let conn = db.conn.borrow();
    let mut stmt = conn.prepare(query)?;
    if stmt.column_count() == 0 {
        stmt.execute(params_from_iter(args))?;
        return Ok(vec![]);
    }
    let cols = stmt
        .column_names()
        .into_iter()
        .map(str::to_string)
        .collect::<Vec<_>>();
    let mut data = stmt.query(params_from_iter(args))?;
    let mut result = Vec::new();
    while let Some(row) = data.next()? {
        let mut fields = Row::new();
        for (i, name) in cols.iter().enumerate() {
            if fields.insert(name.clone(), row.get(i)?).is_some() {
                return Err("duplicate column".into());
            }
        }
        result.push(fields);
    }
    Ok(result)
}
pub fn field(row: &Row, name: &str) -> Outcome<String> {
    match row.get(name) {
        Some(Value::Integer(v)) => Ok(v.to_string()),
        Some(Value::Text(v)) => Ok(v.to_string()),
        _ => Err("expected text or integer field".into()),
    }
}
pub struct Write(String, Vec<Value>);
pub fn statement(query: &str, args: &[Value]) -> Write {
    Write(query.to_owned(), args.to_vec())
}
pub fn once(
    db: &Database,
    scope: &str,
    id: &str,
    writes: &[Write],
    capture: bool,
) -> Outcome<&'static str> {
    if [scope, id]
        .iter()
        .any(|x| x.is_empty() || x.len() > 256 || x.contains('\0'))
    {
        return Err("invalid receipt ID".into());
    }
    let mut hash = Sha256::new();
    let mut frame = |tag: &str, s: &str| {
        hash.update(format!("{tag}{}:", s.len()));
        hash.update(s.as_bytes());
    };
    for Write(q, args) in writes {
        frame("Q", q);
        for v in args {
            match v {
                Value::Text(s) => frame("T", s),
                Value::Integer(i) => frame("I", &i.to_string()),
                _ => return Err("invalid receipt parameter".into()),
            }
        }
    }
    let signature = hex(&hash.finalize());
    let mut conn = db.conn.borrow_mut();
    let tx = conn.transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)?;
    db.internal.store(true, Ordering::Relaxed);
    let prior = (|| -> Outcome<Option<String>> {
        use rusqlite::OptionalExtension;
        tx.execute_batch("CREATE TABLE IF NOT EXISTS __titus_once_v1 (scope TEXT NOT NULL,request TEXT NOT NULL,fingerprint TEXT NOT NULL,PRIMARY KEY(scope,request)) WITHOUT ROWID")?;
        let old = tx
            .query_row(
                "SELECT fingerprint FROM __titus_once_v1 WHERE scope=? AND request=?",
                [scope, id],
                |row| row.get(0),
            )
            .optional()?;
        if old.is_none() {
            tx.execute(
                "INSERT INTO __titus_once_v1 VALUES(?,?,?)",
                [scope, id, &signature],
            )?;
        }
        Ok(old)
    })();
    db.internal.store(false, Ordering::Relaxed);
    if let Some(old) = prior? {
        if old != signature {
            return Err("once conflict".into());
        }
        tx.commit()?;
        return Ok("replay");
    }
    for Write(query, params) in writes {
        match tx.execute(query, params_from_iter(params))? {
            1 => (),
            0 if capture => {
                tx.rollback()?;
                return Ok("rejected");
            }
            _ => return Err("once expected one affected row".into()),
        }
    }
    tx.commit()?;
    Ok("applied")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn reservations_and_access() -> Outcome<()> {
        let mut access = Access::default();
        assert!(access.database(":memory:").is_err());
        assert!(access.file_sha256("events.txt").is_err());
        access.allow("database", ":memory:")?;
        let db = access.database(":memory:")?;
        sql(&db, "CREATE TABLE stock(units INTEGER)", &[])?;
        sql(&db, "INSERT INTO stock VALUES (10)", &[])?;
        let dec = || statement("UPDATE stock SET units=units-?", &[val(&2)]);
        let rejected = statement("DELETE FROM stock WHERE units=0", &[]);
        assert_eq!(
            once(&db, "shop", "id", &[dec(), rejected], true)?,
            "rejected"
        );
        assert_eq!(once(&db, "shop", "id", &[dec()], true)?, "applied");
        assert_eq!(once(&db, "shop", "id", &[dec()], true)?, "replay");
        let changed = statement("UPDATE stock SET units=units-?", &[val(&3)]);
        assert!(once(&db, "shop", "id", &[changed], true).is_err());
        assert_eq!(once(&db, "shop", "id ", &[dec()], true)?, "applied");
        assert!(sql(&db, "SELECT request FROM __titus_once_v1", &[]).is_err());
        let rows = sql(&db, "SELECT units FROM stock", &[])?;
        assert_eq!(field(&rows[0], "units")?, "6");
        Ok(())
    }

    #[test]
    fn message_round_trip() -> Outcome<()> {
        let buyer = signing_keys();
        let recipient = encryption_keys();
        for msg in ["", "carnet d'été — 東京"] {
            let proof = sign(msg, &buyer.private)?;
            assert!(verify(msg, &proof, &buyer.public)?);
            assert!(!verify(&format!("{msg}."), &proof, &buyer.public)?);
            let packet = encrypt(msg, &recipient.public)?;
            assert_eq!(decrypt(&packet, &recipient.private)?, msg);
            assert!(decrypt(&packet[..packet.len() - 1], &recipient.private).is_err());
        }
        Ok(())
    }
}
