from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import models
from ..database import get_db
from .serialize import report, summary

router = APIRouter(prefix="/api/investigations", tags=["investigations"])
Inv = models.Investigation
CATEGORIES = {"critical": "CRITICAL CONCERN", "high": "HIGH CONCERN", "moderate": "MODERATE CONCERN",
              "low": "LOW CONCERN", "inconclusive": "INCONCLUSIVE"}


@router.get("")
def history(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
            q: str = Query("", max_length=100), category: str = Query("", max_length=30), db: Session = Depends(get_db)):
    query = select(Inv)
    if q:
        query = query.where(Inv.claimed_company.icontains(q, autoescape=True) | Inv.summary.icontains(q, autoescape=True))
    if category:
        query = query.where(Inv.risk_category == category)
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(query.order_by(Inv.created_at.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    counts = dict(db.execute(select(Inv.risk_category, func.count()).group_by(Inv.risk_category)).all())
    metrics = {name: counts.get(label, 0) for name, label in CATEGORIES.items()}
    metrics["total"] = sum(counts.values())
    recent = db.scalars(select(Inv).order_by(Inv.created_at.desc()).limit(5)).all()
    return {"items": [summary(r) for r in rows], "total": total, "page": page, "page_size": page_size,
            "metrics": metrics, "recent": [summary(r) for r in recent]}


@router.get("/{investigation_id}")
def get_one(investigation_id: str, db: Session = Depends(get_db)):
    inv = db.get(Inv, investigation_id)
    if not inv:
        raise HTTPException(404, "Investigation not found")
    return report(inv)


@router.delete("/{investigation_id}", status_code=204)
def delete_one(investigation_id: str, db: Session = Depends(get_db)):
    inv = db.get(Inv, investigation_id)
    if not inv:
        raise HTTPException(404, "Investigation not found")
    db.delete(inv)
    db.commit()
    return Response(status_code=204)


@router.delete("")
def delete_many(older_than_days: int | None = Query(None, ge=1, le=3650), all: bool = False, db: Session = Depends(get_db)):
    if older_than_days is None and not all:
        raise HTTPException(400, "Specify older_than_days or all=true")
    query = select(Inv)
    if not all:
        query = query.where(Inv.created_at < datetime.now(timezone.utc) - timedelta(days=older_than_days))
    rows = db.scalars(query).all()
    for inv in rows:
        db.delete(inv)
    db.commit()
    return {"deleted": len(rows)}
