# ws-reference-app

A small login-and-session demo used to test application goldens. It has a Python api with a sign-in form, a worker, a one-shot migration, and three backing services: PostgreSQL, Valkey and an S3 emulator.

`docker compose up` brings it up on http://127.0.0.1:3000. The fixture user is `demo` with the password `demo-password-not-a-secret`, a throwaway test value seeded by `migrate.py`. The database password in `compose.yaml` is a throwaway local value too. Nothing here is a secret.

`.billet/golden.yaml` declares which services stay warm (the backing services) and which run from the checkout (the migration, the api and the worker).
