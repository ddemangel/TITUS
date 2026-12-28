use titus_port::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let recipient = encryption_keys();
    let note = "Pickup at 17h, Menton";
    let envelope = encrypt(&note, &recipient.public)?;
    let restored = decrypt(&envelope, &recipient.private)?;
    println!("{}", title(restored == note));
    Ok(())
}
