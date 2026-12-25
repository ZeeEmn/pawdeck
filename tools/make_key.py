"""Makes the key that signs your updates. Run it once, ever.

The public half goes into updates.py. The private half is saved in your user folder, outside the project.
Anyone who has it can send updates to everyone who uses the panel, and if you lose it, nobody can update.
"""
import re
import sys
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

updates = Path(__file__).resolve().parents[1] / "pawdeck/updates.py"
secret = Path.home() / "pawdeck-signing.key"
if secret.exists():
    sys.exit(f"You already have a key: {secret}")
key = Ed25519PrivateKey.generate()
secret.write_text(key.private_bytes_raw().hex(), encoding="ascii")
text = updates.read_text(encoding="utf-8")
updates.write_text(re.sub(r'^PUBLIC_KEY = "\w*"', f'PUBLIC_KEY = "{key.public_key().public_bytes_raw().hex()}"', text, flags=re.M), encoding="utf-8")
print(f"""Done. The private key is in {secret}

1. Keep a copy somewhere safe, like your password manager.
2. Give it to GitHub, which signs your releases with it. Copy it with:
     Get-Content "{secret}" | Set-Clipboard
   Then, in your repository on GitHub: Settings, Secrets and variables, Actions, New repository secret.
   Name it SIGNING_KEY and paste.
3. Commit the change to updates.py.""")
