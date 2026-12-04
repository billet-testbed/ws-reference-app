"""Create the demo's schema, seed its fixture user, and make its storage bucket."""

import hashlib
import os
import urllib.request

from common import database

# THE FIXTURE USER: a throwaway test account for this demo, not a secret.
FIXTURE_USER = "demo"
FIXTURE_PASSWORD = "demo-password-not-a-secret"
FIXTURE_SALT = "fixture-salt"


def main():
    db = database()
    db.run(
        "CREATE TABLE IF NOT EXISTS users ("
        "name TEXT PRIMARY KEY, salt TEXT NOT NULL, digest TEXT NOT NULL)"
    )
    digest = hashlib.sha256((FIXTURE_SALT + FIXTURE_PASSWORD).encode()).hexdigest()
    db.run(
        "INSERT INTO users (name, salt, digest) VALUES (:n, :s, :d) "
        "ON CONFLICT (name) DO UPDATE SET salt = :s, digest = :d",
        n=FIXTURE_USER, s=FIXTURE_SALT, d=digest,
    )
    db.close()

    req = urllib.request.Request(os.environ["STORAGE_URL"] + "/uploads", method="PUT")
    urllib.request.urlopen(req, timeout=5).close()
    print("migrated")


if __name__ == "__main__":
    main()
