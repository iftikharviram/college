from sqlalchemy.orm import Session

from app.models.fee_head import FeeHead
from app.schemas.fee_head import FeeHeadCreate, FeeHeadUpdate


def get_fee_head(db: Session, fee_head_id: int) -> FeeHead | None:
    return db.query(FeeHead).filter(FeeHead.id == fee_head_id).first()


def get_fee_head_by_name(db: Session, name: str, college_id: int) -> FeeHead | None:
    return db.query(FeeHead).filter(FeeHead.name == name, FeeHead.college_id == college_id).first()


def get_fee_heads(db: Session, college_id: int | None = None) -> list[FeeHead]:
    query = db.query(FeeHead)
    if college_id is not None:
        query = query.filter(FeeHead.college_id == college_id)
    return query.order_by(FeeHead.name).all()


def create_fee_head(db: Session, data: FeeHeadCreate, college_id: int) -> FeeHead:
    fee_head = FeeHead(**data.model_dump(), college_id=college_id)
    db.add(fee_head)
    db.commit()
    db.refresh(fee_head)
    return fee_head


def update_fee_head(db: Session, fee_head: FeeHead, data: FeeHeadUpdate) -> FeeHead:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(fee_head, field, value)
    db.commit()
    db.refresh(fee_head)
    return fee_head


def delete_fee_head(db: Session, fee_head: FeeHead) -> None:
    db.delete(fee_head)
    db.commit()