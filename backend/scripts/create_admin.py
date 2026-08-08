"""
create_admin.py
================
Bootstrap the first user account (ADMIN or DOCTOR). There is no public
signup endpoint by design — every account after this one should be
provisioned by an ADMIN (e.g. via a future admin-only user-management
endpoint, or by running this script again).

Usage (run from the backend/ directory, with the venv/conda env active):

    python -m scripts.create_admin
    python -m scripts.create_admin --email admin@medisense.ai --name "Dr. Admin" --role ADMIN
    python -m scripts.create_admin --non-interactive --email a@b.com --name "A" --role DOCTOR --password "..."

If run with no arguments it prompts interactively and hides the password
input. Refuses to create a duplicate email.
"""
import argparse
import getpass
import sys

from app.db.base import SessionLocal
from app.db.models.user import User, UserRole
from app.core.security import hash_password


def parse_args():
    parser = argparse.ArgumentParser(description="Create the first MediSense AI admin/doctor account.")
    parser.add_argument("--email", help="Login email")
    parser.add_argument("--name", help="Full name")
    parser.add_argument("--role", choices=[r.value for r in UserRole], default="ADMIN",
                         help="Role to assign (default: ADMIN)")
    parser.add_argument("--ward", help="Ward (only meaningful for NURSE)", default=None)
    parser.add_argument("--password", help="Password (omit to be prompted securely)")
    parser.add_argument("--non-interactive", action="store_true",
                         help="Fail instead of prompting for any missing field")
    return parser.parse_args()


def prompt_if_missing(value, prompt_text, non_interactive, secret=False):
    if value:
        return value
    if non_interactive:
        print(f"Error: --{prompt_text.lower().replace(' ', '-')} is required in --non-interactive mode", file=sys.stderr)
        sys.exit(1)
    return getpass.getpass(f"{prompt_text}: ") if secret else input(f"{prompt_text}: ").strip()


def main():
    args = parse_args()

    email = prompt_if_missing(args.email, "Email", args.non_interactive)
    full_name = prompt_if_missing(args.name, "Full name", args.non_interactive)
    role = args.role
    ward = args.ward

    password = args.password
    if not password:
        if args.non_interactive:
            print("Error: --password is required in --non-interactive mode", file=sys.stderr)
            sys.exit(1)
        password = getpass.getpass("Password: ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Error: passwords do not match", file=sys.stderr)
            sys.exit(1)

    if len(password) < 8:
        print("Error: password must be at least 8 characters", file=sys.stderr)
        sys.exit(1)

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email.lower()).first()
        if existing:
            print(f"Error: a user with email '{email}' already exists", file=sys.stderr)
            sys.exit(1)

        user = User(
            email=email.lower(),
            hashed_password=hash_password(password),
            full_name=full_name,
            role=UserRole(role),
            ward=ward,
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print(f"Created user: {user.email} ({user.role.value}) id={user.id}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
