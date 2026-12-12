"""Account Service CLI utilities.

Usage (inside the account-service container):

    python -m app.cli create-support --email support@example.com --password '...'
"""

import argparse
import asyncio
import sys

from sqlalchemy import select

from shared.app.database import async_session_maker
from shared.app.models import User, UserRole
from shared.app.security import hash_password


async def _create_support(email: str, password: str, full_name: str | None) -> None:
    async with async_session_maker() as session:
        result = await session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is None:
            user = User(
                email=email,
                hashed_password=hash_password(password),
                full_name=full_name,
                role=UserRole.SUPPORT,
                is_active=True,
                is_verified=True,
            )
            session.add(user)
            print(f"Created support user {email}")
        else:
            user.role = UserRole.SUPPORT
            user.is_verified = True
            print(f"Promoted existing user {email} to support")

        await session.commit()


def main() -> None:
    parser = argparse.ArgumentParser(usage="__main__")
    subparsers = parser.add_subparsers(dest="command", required=True)

    support = subparsers.add_parser("create-support", help="Create or promote a support user")
    support.add_argument("--email", required=True)
    support.add_argument("--password", required=True)
    support.add_argument("--full-name", default=None)

    args = parser.parse_args()

    if args.command == "create-support":
        asyncio.run(_create_support(args.email, args.password, args.full_name))
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
