from titus.portable import Access, sign, signing_keys, verify

access = Access(__file__)
access.allow("read", "events.txt")
digest = access.file_sha256("events.txt")
report = ("audit-v1|events.txt|" + digest)
auditor = signing_keys()
proof = sign(report, auditor.private)
check = ("audit-v1|events.txt|" + access.file_sha256("events.txt"))
print(verify(check, proof, auditor.public))
print(verify((check + "!"), proof, auditor.public))
access.close()
