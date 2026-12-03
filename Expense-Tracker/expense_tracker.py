import os
from sqlalchemy import create_engine, text, Column, Integer, String, Date, Numeric
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from fastmcp import FastMCP
from pydantic import BaseModel, Field
from datetime import date

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(DATABASE_URL)

with engine.connect() as conn:
    version = conn.execute(text('SELECT version()')).scalar()
    print("Connect to ", version.split(",")[0])


class Base(DeclarativeBase):
    pass


class ExpenseTrackerDB(Base):
    __tablename__ = "expense_tracker"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(50), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    category = Column(String(100), nullable=False)
    payment_method = Column(String(50), nullable=False)
    description = Column(String(500))
    expense_date = Column(Date)


Base.metadata.create_all(bind=engine)

SessionLocal = sessionmaker(bind=engine)


class ExpenseSchema(BaseModel):
    title: str = Field(min_length=1, max_length=50)
    amount: float = Field(gt=0)
    category: str = Field(max_length=100)
    payment_method: str = Field(max_length=50)
    description: str | None = Field(default=None, max_length=500)
    expense_date: date


mcp = FastMCP(name="Expense Tracker")


@mcp.tool()
def add_expense(expense_schema: ExpenseSchema):
    """Add a new expense to the PostgreSQL database."""

    with SessionLocal() as db:
        try:
            new_expense = ExpenseTrackerDB(
                **expense_schema.model_dump()
            )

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
                    "expense_date": str(new_expense.expense_date)
                }
            }

        except Exception:
            db.rollback()
            raise


if __name__ == '__main__':
    mcp.run()
