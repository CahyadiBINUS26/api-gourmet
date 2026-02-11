import os
from pathlib import Path
from django.core.management.utils import get_random_secret_key

BASE_DIR = Path(__file__).resolve().parent
env_path = BASE_DIR / ".env"
env_example_path = BASE_DIR / ".env.example"

if not env_path.exists() and env_example_path.exists():
    env_path.write_text(env_example_path.read_text())
    print("✅ Copied .env.example to .env")

if env_path.exists():
    content = env_path.read_text().splitlines()
else:
    content = []

has_secret = any(line.startswith("SECRET_KEY=") for line in content)

if not has_secret:
    secret_key = get_random_secret_key()
    with open(env_path, "a") as f:
        f.write(f"\nSECRET_KEY={secret_key}\n")
    print("🔑 Generated and added SECRET_KEY to .env")
else:
    print("ℹ️ SECRET_KEY already exists in .env")
