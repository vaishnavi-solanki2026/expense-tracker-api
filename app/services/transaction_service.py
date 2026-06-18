from openpyxl import Workbook
from app.models.transaction import Transaction

def generate_excel(transactions):
    wb = Workbook()
    ws = wb.active

    ws.title = "Transactions"

    ws.append([
        "ID",
        "Title",
        "Amount",
        "Category",
        "Type",
        "Created At"
    ])

    for transaction in transactions:
        ws.append([
            transaction.id,
            transaction.title,
            transaction.amount,
            transaction.category,
            transaction.type,
            str(transaction.created_at)
        ])

    file_name = "transactions.xlsx"

    wb.save(file_name)

    return file_name    