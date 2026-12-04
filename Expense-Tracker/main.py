import os
from datetime import date
from fastmcp import FastMCP
from pydantic import BaseModel, Field

from sqlalchemy import create_engine, text, Column, Integer, Numeric, String, Date
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    version = conn.execute(text('SELECT version()')).scalar()
    print("Connect to ", version.split(',')[0])


class Base(DeclarativeBase):
    pass


class ExpenseTrackerDB(Base):
    __tablename__ = "expense_tracker"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String(50), nullable=False)
    payment_method = Column(String(20), nullable=False)
    description = Column(String(500), nullable=False)
    expense_date = Column(Date)


class ExpenseSchema(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    amount: float | int = Field(gt=0)
    category: str = Field(min_length=1, max_length=50)
    payment_method: str = Field(min_length=1, max_length=20)
    description: str = Field(min_length=1, max_length=100)
    expense_date: date


Base.metadata.create_all(bind=engine)

SessionLocal = sessionmaker(bind=engine)

mcp = FastMCP(name="Expense Tracker")


@mcp.tool()
def add_expense(expense: ExpenseSchema):
    """Add a new expense to the PostgreSQL database."""

    with SessionLocal() as db:
        try:
            new_expense = ExpenseTrackerDB(**expense.model_dump())
            db.add(new_expense)
            db.commit()
            db.refresh(new_expense)

            return {
                "success": True,
                "message": "Expense added successfully",
                "expense": {
                    "id": new_expense.id,
                    "title": new_expense.title,
                    "amount": float(new_expense.amount),
                    "category": new_expense.category,
                    "payment_method": new_expense.payment_method,
                    "description": new_expense.description,
                    "expense_date": str(new_expense.expense_date)
                }
            }
        except Exception:
            db.rollback()
            raise


@mcp.tool()
def get_all_expenses():
    """ Get all expenses from the PostgreSQL database"""
    with SessionLocal() as db:
        try:
            expenses = db.query(ExpenseTrackerDB).all()

            return [
                {
                    "id": expense.id,
                    "title": expense.title,
                    "amount": float(expense.amount),
                    "category": expense.category,
                    "payment_method": expense.payment_method,
                    "description": expense.description,
                    "expense_date": str(expense.expense_date)
                }
                for expense in expenses
            ]

        except Exception:
            db.rollback()
            raise


@mcp.tool()
def get_expense_by_title(expense_title: str):
    """ Get an expense by title from PostgreSQL database"""
    with SessionLocal() as db:
        try:
            expense = db.query(ExpenseTrackerDB).filter(
                ExpenseTrackerDB.title.ilike(expense_title)
            ).first()

            if expense is None:
                return {
                    "success": False,
                    "message": f"No expense found with title: {expense_title}"
                }

            return {
                "id": expense.id,
                "title": expense.title,
                "amount": float(expense.amount),
                "category": expense.category,
                "payment_method": expense.payment_method,
                "description": expense.description,
                "expense_date": str(expense.expense_date)
            }

        except Exception:
            db.rollback()
            raise


@mcp.tool()
def get_expense_bw_dates(start_date: date, end_date: date):
    """ Get all expenses between dates"""
    with SessionLocal() as db:
        try:
            expenses = (
                db.query(ExpenseTrackerDB)
                .filter(
                    ExpenseTrackerDB.expense_date >= start_date,
                    ExpenseTrackerDB.expense_date <= end_date
                )
                .order_by(ExpenseTrackerDB.expense_date)
                .all()
            )

            return [
                {
                    "id": expense.id,
                    "title": expense.title,
                    "amount": float(expense.amount),
                    "category": expense.category,
                    "payment_method": expense.payment_method,
                    "description": expense.description,
                    "expense_date": str(expense.expense_date)
                }
                for expense in expenses
            ]
        except Exception:
            db.rollback()
            raise




if __name__ == '__main__':
    mcp.run()
