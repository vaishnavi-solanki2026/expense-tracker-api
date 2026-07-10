from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import cast, Date, extract
from datetime import date, timedelta
import os
from openpyxl import Workbook
from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.database.db import get_db
from app.models.transaction import Transaction
from app.models.user import User
from app.schemas.transaction import TransactionCreate, TransactionResponse, TransactionUpdate
from app.services.utils import send_excel_email
from app.routes.auth import get_current_user
from fastapi.responses import FileResponse

router = APIRouter()
reports_router = APIRouter(prefix="/statement", tags=["Reports"])

# ==========================================
# 💸 TRANSACTIONS CRUD ENDPOINTS
# ==========================================

@router.post("/transactions", response_model=TransactionResponse)
def create_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    new_transaction = Transaction(
        title=data.title, amount=data.amount, category=data.category, type=data.type
    )
    db.add(new_transaction)
    db.commit()
    db.refresh(new_transaction)
    return new_transaction

@router.get("/transactions/by-date")
def get_transactions_by_date(transaction_date: date, db: Session = Depends(get_db)):
    return db.query(Transaction).filter(cast(Transaction.created_at, Date) == transaction_date).all()

@router.get("/transactions/{id}")
def get_transaction(id: int, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.id == id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction

@router.put("/transactions/{id}", response_model=TransactionResponse)
def update_transaction(id: int, data: TransactionCreate, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.id == id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    transaction.title, transaction.amount, transaction.category, transaction.type = data.title, data.amount, data.category, data.type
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
def patch_transaction(id: int, data: TransactionUpdate, db: Session = Depends(get_db)):
    transaction = db.query(Transaction).filter(Transaction.id == id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    update_data = data.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(transaction, key, value)
    db.commit()
    db.refresh(transaction)
    return transaction    

# 🔓 POST ROUTE VIA EMAIL
@router.post("/transactions/email-excel")
def email_excel_report(
    target_email: str, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transactions = db.query(Transaction).all()
    if not transactions:
        return {"error": "No transactions found to generate a report"}
    try:
        file_path = generate_excel_local(transactions, current_user=current_user)
        send_excel_email(target_email, file_path)
        return {"message": f"Excel report with profile image successfully sent to {target_email}!"}
    except Exception as e:
        return {"error": f"Failed to send email: {str(e)}"}


# ==========================================
# 📊 STRATEGIC EXCEL GENERATOR (STYLING ENGINE)
# ==========================================

def generate_excel_local(transactions, current_user=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Transactions Report"
    
    # Grid lines display enable kiye
    ws.views.sheetView[0].showGridLines = True

    # Typography & Themes setup (Premium Corporate Blue)
    font_title = Font(name="Segoe UI", size=15, bold=True, color="1B365D")
    font_header = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
    font_data = Font(name="Segoe UI", size=11, color="000000")
    font_kpi_val = Font(name="Segoe UI", size=12, bold=True, color="1B365D")
    
    fill_header = PatternFill(start_color="1B365D", end_color="1B365D", fill_type="solid")
    fill_kpi = PatternFill(start_color="F2F4F7", end_color="F2F4F7", fill_type="solid")
    
    thin_side = Side(border_style="thin", color="D1D5DB")
    border_all = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
    
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")
    align_right = Alignment(horizontal="right", vertical="center")

    # Layout Heights adjustments
    ws.row_dimensions[1].height = 35
    ws.row_dimensions[2].height = 20
    ws.row_dimensions[3].height = 20

    # User Profile Data extract kiya safely
    user_name = current_user.username.upper() if current_user else "GUEST USER"
    user_email = current_user.email if current_user else "NOT AVAILABLE"
    user_profile_image = current_user.profile_image_path if current_user and hasattr(current_user, 'profile_image_path') else None

    # Excel Header section injection
    if user_profile_image:
        clean_path = user_profile_image.lstrip("/")
        absolute_image_path = os.path.abspath(clean_path)
        if os.path.exists(absolute_image_path):
            try:
                img = OpenpyxlImage(absolute_image_path)
                img.width, img.height = 85, 85
                ws.add_image(img, "A1") 
            except Exception as e:
                print(f"Image scaling exception: {e}")

    # Main Dashboard Typography Mapping
    ws.merge_cells("B1:F1")
    ws["B1"] = "PERSONAL EXPENSE FINANCIAL STATEMENT"
    ws["B1"].font = font_title
    ws["B1"].alignment = Alignment(horizontal="left", vertical="center")

    ws.merge_cells("B2:F2")
    ws["B2"] = f"PREPARED FOR: {user_name}"
    ws["B2"].font = Font(name="Segoe UI", size=11, bold=True, color="4B5563")
    ws["B2"].alignment = Alignment(horizontal="left", vertical="center")

    ws.merge_cells("B3:F3")
    ws["B3"] = f"EMAIL: {user_email}"
    ws["B3"].font = Font(name="Segoe UI", size=10, italic=True, color="6B7280")
    ws["B3"].alignment = Alignment(horizontal="left", vertical="center")

    # Financial Calculations dashboard logic
    total_income = sum(t.amount for t in transactions if str(t.type).lower() == "income")
    total_expense = sum(t.amount for t in transactions if str(t.type).lower() == "expense")
    net_savings = total_income - total_expense

    # Formatting Dashboard Metrics Cards
    ws["B5"] = "Total Income"; ws["C5"] = "Total Expenses"; ws["D5"] = "Net Balance"
    ws["B6"] = f"${total_income:,.2f}"; ws["C6"] = f"${total_expense:,.2f}"; ws["D6"] = f"${net_savings:,.2f}"

    for col in ["B", "C", "D"]:
        ws[f"{col}5"].font = Font(name="Segoe UI", size=9, bold=True, color="5C6B73")
        ws[f"{col}5"].fill = fill_kpi; ws[f"{col}5"].alignment = align_center; ws[f"{col}5"].border = border_all
        ws[f"{col}6"].font = font_kpi_val
        ws[f"{col}6"].fill = fill_kpi; ws[f"{col}6"].alignment = align_center; ws[f"{col}6"].border = border_all

    # Data Main Grid Table Setup
    current_row = 8
    ws.row_dimensions[current_row].height = 26
    headers = ["ID", "Title / Description", "Amount Logged", "Category", "Cashflow Type", "Date Created"]
    
    for col_num, header_title in enumerate(headers, 1):
        cell = ws.cell(row=current_row, column=col_num, value=header_title)
        cell.font = font_header; cell.fill = fill_header; cell.alignment = align_center; cell.border = border_all
    
    # Table data parsing loop
    for txn in transactions:
        current_row += 1
        ws.row_dimensions[current_row].height = 20
        
        c_id = ws.cell(row=current_row, column=1, value=txn.id)
        c_title = ws.cell(row=current_row, column=2, value=str(txn.title).title())
        c_amount = ws.cell(row=current_row, column=3, value=float(txn.amount))
        c_category = ws.cell(row=current_row, column=4, value=str(txn.category).capitalize())
        c_type = ws.cell(row=current_row, column=5, value=str(txn.type).upper())
        c_date = ws.cell(row=current_row, column=6, value=str(txn.created_at)[:10])
        
        c_amount.number_format = '$#,##0.00'

        for cell in [c_id, c_title, c_amount, c_category, c_type, c_date]:
            cell.font = font_data; cell.border = border_all
            
        c_id.alignment = align_center; c_title.alignment = align_left; c_amount.alignment = align_right
        c_category.alignment = align_center; c_type.alignment = align_center; c_date.alignment = align_center

        if str(txn.type).lower() == "income":
            c_type.font = Font(name="Segoe UI", size=11, bold=True, color="2E7D32")
        else:
            c_type.font = Font(name="Segoe UI", size=11, bold=True, color="C62828")

    # Grid columns length autofit padding adjustment
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.row < 4: continue
            if cell.value: max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

    file_path = "static/transactions.xlsx"
    wb.save(file_path)
    return file_path


# ==========================================
# 📈 FIXED REPORTS ENDPOINTS (GET METHOD VIA EMAIL)
# ==========================================

# 1. 📅 DAILY STATEMENT
@reports_router.get("/daily-email")
def email_daily_statement(
    target_email: str,
    target_date: date = Query(default=date.today(), description="Select date for daily statement"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    transactions = db.query(Transaction).filter(
        extract('year', Transaction.created_at) == target_date.year,
        extract('month', Transaction.created_at) == target_date.month,
        extract('day', Transaction.created_at) == target_date.day
    ).all()

    if not transactions:
        raise HTTPException(status_code=404, detail="No transactions found for this day")

    file_path = generate_excel_local(transactions, current_user=current_user)
    send_excel_email(target_email, file_path)
    return {"message": f"Daily statement for {target_date} sent to {target_email} successfully!"}


# 2. 🗓️ LAST 30 DAYS STATEMENT
@reports_router.get("/last30days-email")
def email_last_30_days_statement(
    target_email: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    today = date.today()
    thirty_days_ago = today - timedelta(days=30)
    transactions = db.query(Transaction).filter(Transaction.created_at >= thirty_days_ago).all()

    if not transactions:
        raise HTTPException(status_code=404, detail="No transactions found for the last 30 days")

    file_path = generate_excel_local(transactions, current_user=current_user)
    send_excel_email(target_email, file_path)
    return {"message": f"Last 30 days statement report sent to {target_email} successfully!"}


# 3. 📊 MONTHLY STATEMENT
@reports_router.get("/monthly/{year}/{month}")
def get_monthly_statement(
    year: int,
    month: int,
    target_email: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="Month must be between 1 and 12")

    transactions = db.query(Transaction).filter(
        extract('year', Transaction.created_at) == year,
        extract('month', Transaction.created_at) == month
    ).all()

    if not transactions:
        raise HTTPException(status_code=404, detail=f"No transactions found for {year}-{month:02d}")

    file_path = generate_excel_local(transactions, current_user=current_user)
    send_excel_email(target_email, file_path)
    return {"message": f"Monthly statement report for {year}-{month} sent to {target_email} successfully!"}