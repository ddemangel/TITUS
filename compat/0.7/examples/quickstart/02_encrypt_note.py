from titus.portable import decrypt, encrypt, encryption_keys

recipient = encryption_keys()
note = "Pickup at 17h, Menton"
envelope = encrypt(note, recipient.public)
restored = decrypt(envelope, recipient.private)
print((restored == note))
