from titus.portable import sign, signing_keys, verify

author = signing_keys()
message = "Approve 2 notebooks"
proof = sign(message, author.private)
print(verify(message, proof, author.public))
print(verify("Approve 20 notebooks", proof, author.public))
