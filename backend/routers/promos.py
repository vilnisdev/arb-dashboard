from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from database import get_db
from services.promo_service import (
    list_promos as _list_promos,
    list_active_promos as _list_active_promos,
    create_promo as _create_promo,
    delete_promo as _delete_promo,
    promo_to_dict,
)

router = APIRouter(prefix="/api/promos", tags=["promos"])


@router.get("")
def list_promos(
    user: str | None = Query(None),
    book: str | None = Query(None),
    db: Session = Depends(get_db),
):
    promos = _list_promos(db, user=user, book=book)
    return {"promos": [promo_to_dict(p) for p in promos]}


@router.get("/active")
def active_promos(db: Session = Depends(get_db)):
    promos = _list_active_promos(db)
    return {"promos": [promo_to_dict(p) for p in promos]}


@router.post("", status_code=201)
async def create_promo(body: dict, db: Session = Depends(get_db)):
    promo = _create_promo(db, body)
    return promo_to_dict(promo)


@router.delete("/{promo_id}", status_code=204)
def remove_promo(promo_id: int, db: Session = Depends(get_db)):
    _delete_promo(db, promo_id)
    return Response(status_code=204)
