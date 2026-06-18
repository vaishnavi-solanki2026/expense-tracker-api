import smtplib
from email.message import EmailMessage
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ⚠️ Paste your actual 16-letter Gmail App Password here (with NO spaces)
SENDER_EMAIL = "vaishnavisolanki76@gmail.com"
SENDER_PASSWORD = "ysaahzqtxoihvasd" 

def hash_password(password: str) -> str:
    """Hash password using bcrypt"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password"""
    return pwd_context.verify(plain_password, hashed_password)


def send_email(to_email, otp):
    msg = EmailMessage()
    msg.set_content(f"Your OTP is: {otp}")

    msg["Subject"] = "Expense Tracker OTP"
    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(SENDER_EMAIL, SENDER_PASSWORD)
    server.send_message(msg)
    server.quit()


def send_excel_email(to_email, file_path):
    msg = EmailMessage()

    msg["Subject"] = "Transaction Report"
    msg["From"] = SENDER_EMAIL
    msg["To"] = to_email

    msg.set_content("Please find attached transaction report.")

    with open(file_path, "rb") as f:
        file_data = f.read()

    msg.add_attachment(
        file_data,
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="transactions.xlsx"  # Kept it clean as a download filename
    )

    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(SENDER_EMAIL, SENDER_PASSWORD)
    server.send_message(msg)
    server.quit()