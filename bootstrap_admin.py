"""Initialize FireReady and create the first admin from private host environment values.

Passwords are not included in source control or printed to the server log.
Existing admins are not changed by subsequent deploys.
"""
import os
from app import db, init_db, iso_now, password_hash

def main():
    init_db()
    username = os.environ.get("FIREREADY_ADMIN_USERNAME", "admin").strip()
    password = os.environ.get("FIREREADY_ADMIN_PASSWORD", "")
    if not username or len(username) > 80:
        raise SystemExit("Set a valid FIREREADY_ADMIN_USERNAME (1 to 80 characters).")
    if len(password) < 12:
        raise SystemExit("Set FIREREADY_ADMIN_PASSWORD privately (at least 12 characters).")
    with db() as conn:
        row = conn.execute("SELECT id FROM users WHERE role='admin' LIMIT 1").fetchone()
        if row is None:
            conn.execute(
                "INSERT INTO users(username,password_hash,role,created_at) VALUES(?,?,?,?)",
                (username, password_hash(password), "admin", iso_now()),
            )
            print("Initial administrator created.")
        else:
            print("Administrator already exists; no password changes made.")
    print("FireReady database initialized.")

if __name__ == "__main__":
    main()
