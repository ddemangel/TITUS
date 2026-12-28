use titus_port::*;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let author = signing_keys();
    let message = "Approve 2 notebooks";
    let proof = sign(&message, &author.private)?;
    println!("{}", title(verify(&message, &proof, &author.public)?));
    println!("{}", title(verify(&"Approve 20 notebooks", &proof, &author.public)?));
    Ok(())
}
