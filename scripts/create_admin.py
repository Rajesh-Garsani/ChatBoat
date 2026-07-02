import asyncio

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import User


async def main() -> None:
    async with SessionLocal() as session:
        existing = (await session.execute(select(User).where(User.email == str(settings.admin_email).lower()))).scalar_one_or_none()
        if existing:
            print("Administrator already exists.")
            return
        session.add(User(email=str(settings.admin_email).lower(), password_hash=hash_password(settings.admin_password), is_admin=True))
        await session.commit()
        print("Administrator created. Change the configured password after first deployment.")


if __name__ == "__main__":
    asyncio.run(main())
