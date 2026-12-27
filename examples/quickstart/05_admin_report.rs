use titus_port::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut access = Access::default();
    access.allow("read", "events.txt")?;
    let digest = access.file_sha256("events.txt")?;
    let report = join(&"audit-v1|events.txt|", &digest);
    let auditor = signing_keys();
    let proof = sign(&report, &auditor.private)?;
    let check = join(&"audit-v1|events.txt|", &access.file_sha256("events.txt")?);
    println!("{}", title(verify(&check, &proof, &auditor.public)?));
    println!("{}", title(verify(&join(&check, &"!"), &proof, &auditor.public)?));
    Ok(())
}
