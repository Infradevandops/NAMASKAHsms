with open("/root/vrenum/.env.production", "rb") as f:
    content = f.read()
# Replace HTML entity with real ampersand
content = content.replace(b"&amp;", b"&")
with open("/root/vrenum/.env.production", "wb") as f:
    f.write(content)
# Verify
with open("/root/vrenum/.env.production", "rb") as f:
    content = f.read()
idx = content.find(b"sslmode")
print(repr(content[idx : idx + 40]))
print("done")
