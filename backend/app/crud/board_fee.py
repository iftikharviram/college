from sqlalchemy.orm import Session, joinedload

from app.models.board_fee_schedule import BoardFeeSchedule
from app.schemas.board_fee_schedule import BoardFeeScheduleCreate, BoardFeeScheduleUpdate


def get_board_fee_schedule(db: Session, schedule_id: int) -> BoardFeeSchedule | None:
    return (
        db.query(BoardFeeSchedule)
        .options(joinedload(BoardFeeSchedule.college_class))
        .filter(BoardFeeSchedule.id == schedule_id)
        .first()
    )


def get_board_fee_schedules(db: Session, college_id: int | None = None) -> list[BoardFeeSchedule]:
    query = db.query(BoardFeeSchedule).options(joinedload(BoardFeeSchedule.college_class))
    if college_id is not None:
        query = query.filter(BoardFeeSchedule.college_id == college_id)
    return query.order_by(BoardFeeSchedule.effective_date.desc()).all()


def create_board_fee_schedule(db: Session, data: BoardFeeScheduleCreate, college_id: int) -> BoardFeeSchedule:
    schedule = BoardFeeSchedule(**data.model_dump(), college_id=college_id)
    db.add(schedule)
    db.commit()
    db.refresh(schedule)
    return schedule


def update_board_fee_schedule(db: Session, schedule: BoardFeeSchedule, data: BoardFeeScheduleUpdate) -> BoardFeeSchedule:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(schedule, field, value)
    db.commit()
    db.refresh(schedule)
    return schedule


def delete_board_fee_schedule(db: Session, schedule: BoardFeeSchedule) -> None:
    db.delete(schedule)
    db.commit()