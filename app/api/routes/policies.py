from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import AdminUser, DB
from app.models import CrawlPolicy
from app.schemas.crawls import PolicyCreate, PolicyRead

router = APIRouter(prefix="/policies", tags=["Policies"])


@router.post("", response_model=PolicyRead, status_code=status.HTTP_201_CREATED)
async def create_policy(payload: PolicyCreate, db: DB, _: AdminUser) -> CrawlPolicy:
    if (await db.execute(select(CrawlPolicy).where(CrawlPolicy.name == payload.name))).scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Policy name already exists")
    policy = CrawlPolicy(**payload.model_dump())
    db.add(policy)
    await db.commit()
    await db.refresh(policy)
    return policy


@router.get("", response_model=list[PolicyRead])
async def list_policies(db: DB, _: AdminUser) -> list[CrawlPolicy]:
    return list((await db.scalars(select(CrawlPolicy).order_by(CrawlPolicy.created_at.desc()))).all())
