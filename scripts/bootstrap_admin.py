"""Create the first administrator using psql and the backend's scrypt format."""

from __future__ import annotations

import getpass
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.utils.password_hashing import hash_password  # noqa: E402

USERNAME_PATTERN = re.compile(r"^[a-z0-9_.-]+$")
LOCAL_PSQL = ROOT / "tools" / "postgresql16-bin" / "pgsql" / "bin" / "psql.exe"


def _psql_path() -> str | None:
    if LOCAL_PSQL.is_file():
        return str(LOCAL_PSQL)
    return shutil.which("psql")


def _connection_environment(database_url: str) -> dict[str, str]:
    parsed = urlsplit(database_url)
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
        raise ValueError("Enter a valid PostgreSQL connection URL.")
    if not parsed.username or parsed.password is None or not parsed.path.strip("/"):
        raise ValueError("The connection URL must include its user, password, host, and database.")

    environment = os.environ.copy()
    environment.pop("DATABASE_URL", None)
    environment.update(
        {
            "PGHOST": parsed.hostname,
            "PGPORT": str(parsed.port or 5432),
            "PGUSER": unquote(parsed.username),
            "PGPASSWORD": unquote(parsed.password),
            "PGDATABASE": unquote(parsed.path.lstrip("/")),
            "PGSSLMODE": "require",
            "PGCONNECT_TIMEOUT": "10",
        }
    )
    return environment


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def main() -> int:
    psql = _psql_path()
    if not psql:
        print("psql was not found. Install PostgreSQL client tools or add psql to PATH.", file=sys.stderr)
        return 1

    database_url = os.getenv("DATABASE_URL") or getpass.getpass("External PostgreSQL URL: ").strip()
    try:
        environment = _connection_environment(database_url)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    username = input("Administrator username (lowercase letters, numbers, ., _, -): ").strip()
    if not 3 <= len(username) <= 120 or not USERNAME_PATTERN.fullmatch(username):
        print("Username must be 3-120 characters using lowercase letters, numbers, '.', '_' or '-'.", file=sys.stderr)
        return 1

    password = getpass.getpass("Administrator password (12-256 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if not 12 <= len(password) <= 256:
        print("Password must be 12-256 characters.", file=sys.stderr)
        return 1
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 1

    password_hash = hash_password(password)
    sql = f"""
DO $bootstrap$
DECLARE
    admin_role_id BIGINT;
BEGIN
    SELECT role_id INTO admin_role_id
    FROM role
    WHERE role_name = 'administrator'
    FOR UPDATE;

    IF admin_role_id IS NULL THEN
        RAISE EXCEPTION 'Administrator role is missing; run database/setup.sql first.';
    END IF;
    IF EXISTS (SELECT 1 FROM app_user WHERE role_id = admin_role_id) THEN
        RAISE EXCEPTION 'An administrator already exists; use that account or the authenticated provisioning API.';
    END IF;
    IF EXISTS (SELECT 1 FROM app_user WHERE username = {_sql_literal(username)}) THEN
        RAISE EXCEPTION 'That username is already in use.';
    END IF;

    INSERT INTO app_user (customer_id, username, password_hash, role_id)
    VALUES (NULL, {_sql_literal(username)}, {_sql_literal(password_hash)}, admin_role_id);
END
$bootstrap$;
"""

    sql_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".sql", encoding="utf-8", delete=False
        ) as sql_file:
            sql_file.write(sql)
            sql_path = Path(sql_file.name)
        completed = subprocess.run(
            [psql, "-v", "ON_ERROR_STOP=1", "-f", str(sql_path)],
            cwd=ROOT,
            env=environment,
            check=False,
        )
    except OSError as exc:
        print(f"Unable to run psql: {exc}", file=sys.stderr)
        return 1
    finally:
        if sql_path is not None:
            sql_path.unlink(missing_ok=True)

    if completed.returncode != 0:
        return completed.returncode

    print(f"Created administrator account '{username}'. Sign in with this username.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
