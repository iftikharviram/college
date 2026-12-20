from sqlalchemy.orm import Session, joinedload

from app.models.fee_structure import FeeStructure
from app.schemas.fee_structure import FeeStructureCreate, FeeStructureUpdate


def get_fee_structure(db: Session, structure_id: int) -> FeeStructure | None:
    return (
        db.query(FeeStructure)
        .options(joinedload(FeeStructure.fee_head))
        .filter(FeeStructure.id == structure_id)
        .first()
    )


def get_fee_structures(db: Session, fee_group_id: int | None = None, college_id: int | None = None) -> list[FeeStructure]:
    query = db.query(FeeStructure).options(joinedload(FeeStructure.fee_head))
    if fee_group_id is not None:
        query = query.filter(FeeStructure.fee_group_id == fee_group_id)
    if college_id is not None:
        query = query.filter(FeeStructure.college_id == college_id)
    return query.all()


def create_fee_structure(db: Session, data: FeeStructureCreate, college_id: int) -> FeeStructure:
    structure = FeeStructure(**data.model_dump(), college_id=college_id)
    db.add(structure)
    db.commit()
    db.refresh(structure)
    return structure


def update_fee_structure(db: Session, structure: FeeStructure, data: FeeStructureUpdate) -> FeeStructure:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(structure, field, value)
    db.commit()
    db.refresh(structure)
    return structure


def delete_fee_structure(db: Session, structure: FeeStructure) -> None:
    db.delete(structure)
    db.commit()