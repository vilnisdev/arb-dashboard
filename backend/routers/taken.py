from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session

from database import get_db
from services.taken_service import take_opportunity, list_taken, settle_opportunity, taken_to_dict

router = APIRouter(prefix="/api/taken", tags=["taken"])


@router.post("", status_code=201)
def create_taken(data: dict = Body(...), db: Session = Depends(get_db)):
    taken = take_opportunity(db, data)
    return taken_to_dict(taken)


@router.get("")
def get_taken(status: str | None = None, db: Session = Depends(get_db)):
    records = list_taken(db, status)
    return {"taken": [taken_to_dict(t) for t in records]}


@router.patch("/{taken_id}/settle")
def settle(taken_id: int, data: dict = Body(...), db: Session = Depends(get_db)):
    taken = settle_opportunity(db, taken_id, data["actual_profit"])
    return taken_to_dict(taken)
