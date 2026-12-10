import os
import sqlite3
from contextlib import closing
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title="BudgetBuddy")
DB = os.getenv("BUDGET_DB", "budget.db")


class Transaction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    description: str = Field(min_length=1, max_length=100)
    amount_agorot: int = Field(strict=True, gt=0, le=100_000_000)
    kind: Literal["income", "expense"]
    category: Literal["Salary", "Housing", "Food", "Transport", "Leisure", "Other"]
    day: date


def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE IF NOT EXISTS transactions (id INTEGER PRIMARY KEY AUTOINCREMENT, description TEXT, amount_agorot INTEGER, kind TEXT, category TEXT, day TEXT)"
    )
    db.commit()
    return db


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/transactions")
def list_transactions():
    with closing(connect()) as db:
        return [
            dict(row) for row in db.execute("SELECT * FROM transactions ORDER BY id")
        ]


@app.post("/transactions", status_code=201)
def create_transaction(item: Transaction, response: Response):
    with closing(connect()) as db, db:
        cursor = db.execute(
            "INSERT INTO transactions (description, amount_agorot, kind, category, day) VALUES (?, ?, ?, ?, ?)",
            tuple(item.model_dump(mode="json").values()),
        )
        item_id = cursor.lastrowid
    response.headers["Location"] = f"/transactions/{item_id}"
    return {"id": item_id, **item.model_dump()}


@app.get("/transactions/{item_id}")
def get_transaction(item_id: int):
    with closing(connect()) as db:
        row = db.execute("SELECT * FROM transactions WHERE id=?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Transaction not found")
    return dict(row)


@app.put("/transactions/{item_id}")
def update_transaction(item_id: int, item: Transaction):
    with closing(connect()) as db, db:
        cursor = db.execute(
            "UPDATE transactions SET description=?, amount_agorot=?, kind=?, category=?, day=? WHERE id=?",
            (*item.model_dump(mode="json").values(), item_id),
        )
        if not cursor.rowcount:
            raise HTTPException(404, "Transaction not found")
    return {"id": item_id, **item.model_dump()}


@app.delete("/transactions/{item_id}", status_code=204)
def delete_transaction(item_id: int):
    with closing(connect()) as db, db:
        if not db.execute("DELETE FROM transactions WHERE id=?", (item_id,)).rowcount:
            raise HTTPException(404, "Transaction not found")
    return Response(status_code=204)


@app.get("/summary")
def summary(goal_agorot: int = 200000):
    if goal_agorot < 0:
        raise HTTPException(422, "Goal must be non-negative")
    month = date.today().strftime("%Y-%m")
    rows = [r for r in list_transactions() if r["day"].startswith(month)]
    income = sum(r["amount_agorot"] for r in rows if r["kind"] == "income")
    expenses = sum(r["amount_agorot"] for r in rows if r["kind"] == "expense")
    balance = income - expenses
    categories: dict[str, int] = {}
    for r in rows:
        if r["kind"] == "expense":
            categories[r["category"]] = (
                categories.get(r["category"], 0) + r["amount_agorot"]
            )
    gap = max(0, goal_agorot - balance)
    return {
        "month": month,
        "income": income,
        "expenses": expenses,
        "balance": balance,
        "savings_rate": round(balance / income * 100, 1) if income else 0,
        "goal": goal_agorot,
        "gap": gap,
        "categories": categories,
        "recommendation": f"Reduce spending or increase income by ₪{gap / 100:,.2f} to meet your goal."
        if gap
        else "Your monthly surplus meets your goal.",
    }
