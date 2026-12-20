from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.expense import Expense
from app.models.expense_category import ExpenseCategory
from app.schemas.expense_category import ExpenseCategoryCreate, ExpenseCategoryUpdate

DEFAULT_CATEGORIES: list[tuple[str, str | None]] = [
    ("Electricity", "#f59e0b"),
    ("Gas", "#f97316"),
    ("Water", "#3b82f6"),
    ("Internet", "#06b6d4"),
    ("Stationery", "#8b5cf6"),
    ("Tea / Refreshments", "#ec4899"),
    ("Cleaning Supplies", "#14b8a6"),
    ("Maintenance", "#ef4444"),
    ("Transport", "#84cc16"),
    ("Marketing", "#a855f7"),
    ("Miscellaneous", "#6b7280"),
]


def ensure_default_categories(db: Session, college_id: int) -> None:
    """Seed the starter expense category set once per college (idempotent)."""
    existing = db.query(ExpenseCategory).filter(ExpenseCategory.college_id == college_id).count()
    if existing:
        return
    for name, color in DEFAULT_CATEGORIES:
        db.add(ExpenseCategory(college_id=college_id, name=name, color=color, is_default=True))
    db.commit()


def get_expense_category(db: Session, category_id: int) -> ExpenseCategory | None:
    return db.query(ExpenseCategory).filter(ExpenseCategory.id == category_id).first()


def get_expense_category_by_name(db: Session, college_id: int, name: str) -> ExpenseCategory | None:
    return db.query(ExpenseCategory).filter(ExpenseCategory.college_id == college_id, ExpenseCategory.name == name).first()


def get_expense_categories(db: Session, college_id: int, include_inactive: bool = False) -> list[ExpenseCategory]:
    ensure_default_categories(db, college_id)
    query = db.query(ExpenseCategory).filter(ExpenseCategory.college_id == college_id)
    if not include_inactive:
        query = query.filter(ExpenseCategory.is_active.is_(True))
    counts = dict(
        db.query(Expense.expense_category_id, func.count(Expense.id))
        .filter(Expense.college_id == college_id, Expense.status == "active")
        .group_by(Expense.expense_category_id)
        .all()
    )
    categories = query.order_by(ExpenseCategory.name.asc()).all()
    for category in categories:
        category.expense_count = counts.get(category.id, 0)  # type: ignore[attr-defined]
    return categories


def create_expense_category(db: Session, data: ExpenseCategoryCreate, college_id: int) -> ExpenseCategory:
    category = ExpenseCategory(college_id=college_id, **data.model_dump())
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


def update_expense_category(db: Session, category: ExpenseCategory, data: ExpenseCategoryUpdate) -> ExpenseCategory:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(category, field, value)
    db.commit()
    db.refresh(category)
    return category


def delete_expense_category(db: Session, category: ExpenseCategory) -> None:
    db.delete(category)
    db.commit()
