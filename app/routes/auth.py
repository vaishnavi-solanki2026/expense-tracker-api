import random
import smtplib
from email.mime.text import MIMEText
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database.db import SessionLocal
from app.services.utils import hash_password, verify_password
from app.models.user import User
from jose import jwt
from datetime import datetime, timedelta
from fastapi import Form

router = APIRouter(prefix="/auth", tags=["Auth"])

SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"

# Configuration for sending email via Gmail
#  Replace these with your actual Gmail and an "App Password"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "vaishnavisolanki76@gmail.com" 
SENDER_PASSWORD = "ysaahzqtxoihvasd" 

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_token(data: dict):
    data.update({"exp": datetime.utcnow() + timedelta(hours=24)})
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

# Helper function to send the OTP email
def send_otp_email(receiver_email: str, otp_code: str):
    msg = MIMEText(f"Your OTP code for Expense Tracker registration is: {otp_code}")
    msg["Subject"] = "Expense Tracker - Verify Your Account"
    msg["From"] = SENDER_EMAIL
    msg["To"] = receiver_email

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, receiver_email, msg.as_string())
    except Exception as e:
        print(f"Failed to send email: {e}")
        raise HTTPException(status_code=500, detail="Failed to send OTP email")


@router.post("/register")
def register(username: str, email: str, password: str, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # 1. Generate a random 6-digit OTP
    random_otp = str(random.randint(100000, 999999))
    
    # 2. Create the user with is_verified=False and save the OTP
    new_user = User(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        is_verified=False,
        otp=random_otp
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # 3. Send the OTP email
    send_otp_email(email, random_otp)
    
    return {"message": "OTP sent to your email. Please verify your account."}


@router.post("/verify-otp")
def verify_otp(email: str, otp: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Check if the OTP matches
    if user.otp != otp:
        raise HTTPException(status_code=400, detail="Invalid OTP code")
    
    # Update user status to verified and clear the OTP
    user.is_verified = True
    user.otp = None
    db.commit()
    
    return {"message": "Account verified successfully! You can now log in."}


@router.post("/login")
def login(
    form_data: OAuth2PasswordRequestForm = Depends(), 
    db: Session = Depends(get_db)
):
    # 1. Swagger inputs map directly to form_data.username and form_data.password
    user = db.query(User).filter(User.email == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    
    # 2. Prevent unverified users from logging in
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your account via OTP first")
        
    # 3. Create and return the valid payload access token
    token = create_token({"sub": user.email})
    return {"access_token": token, "token_type": "bearer"}