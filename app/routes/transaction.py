from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import cast, Date
from datetime import date
from app.database.db import get_db
from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate, TransactionResponse, TransactionUpdate
from sqlalchemy import Column, Integer, String
from app.database.db import Base
from app.services.transaction_service import generate_excel
from app.services.utils import send_excel_email
from app.models.user import User
from fastapi.responses import FileResponse
from sqlalchemy import extract
from datetime import date, timedelta


router = APIRouter()
# Create a separate router category for the "Reports" section in Swagger
reports_router = APIRouter(prefix="/statement", tags=["Reports"])

# Create Transaction
@router.post("/transactions", response_model=TransactionResponse)
def create_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    new_transaction = Transaction(
        title=data.title,
        amount=data.amount,
        category=data.category,
        type=data.type
    )
    db.add(new_transaction)
    db.commit()
    db.refresh(new_transaction)
    return new_transaction

#query parameter
@router.get("/transactions/by-date")
def get_transactions_by_date(transaction_date: date, db: Session = Depends(get_db)):

    data = db.query(Transaction).filter(
        cast(Transaction.created_at, Date) == transaction_date
    ).all()

    return data

# Get All Transactions

@router.get("/transactions/{id}")
def get_transaction(id: int, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.id == id).first()
    return transaction

    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    return transaction


@router.put("/transactions/{id}", response_model=TransactionResponse)
def update_transaction(id: int, data: TransactionCreate, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.id == id).first()

    if not transaction:
        return {"error": "Transaction not found"}

    transaction.title = data.title
    transaction.amount = data.amount
    transaction.category = data.category
    transaction.type = data.type

    db.commit()
    db.refresh(transaction)
    return transaction

@router.delete("/transactions/{id}")
def delete_transaction(id: int, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.id == id).first()

    if not transaction:
        return {"error": "Transaction not found"}

    db.delete(transaction)
    db.commit()

    return {"message": "Transaction deleted successfully"}    


@router.patch("/transactions/{id}")
def update_transaction(
    id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db)
):
    transaction = db.query(Transaction).filter(
        Transaction.id == id
    ).first()

    if not transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found"
        )

    update_data = data.dict(exclude_unset=True)

    for key, value in update_data.items():
        setattr(transaction, key, value)

    db.commit()
    db.refresh(transaction)

    return transaction    

@router.post("/transactions/email-excel")
def email_excel_report(
    target_email: str, 
    db: Session = Depends(get_db)
):
    # 1. Fetch all transactions
    transactions = db.query(Transaction).all()
    if not transactions:
        return {"error": "No transactions found to generate a report"}

    try:
        # 2. Use your existing service to generate the Excel file path
        file_path = generate_excel(transactions)

        # 3. Pass target_email directly without the keyword name
        send_excel_email(target_email, file_path)
        
        return {"message": f"Excel report successfully sent to {target_email}"}
        
    except Exception as e:
        return {"error": f"Failed to send email: {str(e)}"}




# 1. 📅 DAILY STATEMENT ENDPOINT
@reports_router.get("/daily")
def get_daily_statement(
    target_date: date = Query(default=date.today(), description="Select date for daily statement"),
    db: Session = Depends(get_db)
):
    transactions = db.query(Transaction).filter(
        extract('year', Transaction.created_at) == target_date.year,
        extract('month', Transaction.created_at) == target_date.month,
        extract('day', Transaction.created_at) == target_date.day
    ).all()

    if not transactions:
        raise HTTPException(status_code=404, detail="No transactions found for this day")

    file_path = generate_excel(transactions)
    return FileResponse(
        path=file_path,
        filename=f"daily_statement_{target_date}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# 2. 🗓️ LAST 30 DAYS STATEMENT ENDPOINT
@reports_router.get("/last30days")
def get_last_30_days_statement(db: Session = Depends(get_db)):
    today = date.today()
    thirty_days_ago = today - timedelta(days=30)

    # Filter transactions between 30 days ago and today
    transactions = db.query(Transaction).filter(
        Transaction.created_at >= thirty_days_ago
    ).all()

    if not transactions:
        raise HTTPException(status_code=404, detail="No transactions found for the last 30 days")

    file_path = generate_excel(transactions)
    return FileResponse(
        path=file_path,
        filename="statement_last_30_days.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# 3. 📊 MONTHLY STATEMENT ENDPOINT (With Path Parameters)
@reports_router.get("/monthly/{year}/{month}")
def get_monthly_statement(
    year: int,
    month: int,
    db: Session = Depends(get_db)
):
    # Validate month input range
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="Month must be between 1 and 12")

    transactions = db.query(Transaction).filter(
        extract('year', Transaction.created_at) == year,
        extract('month', Transaction.created_at) == month
    ).all()

    if not transactions:
        raise HTTPException(status_code=404, detail=f"No transactions found for {year}-{month:02d}")

    file_path = generate_excel(transactions)
    return FileResponse(
        path=file_path,
        filename=f"monthly_statement_{year}_{month}.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )        