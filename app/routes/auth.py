import random
import smtplib
from email.mime.text import MIMEText
from fastapi import APIRouter, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database.db import SessionLocal
from app.services.utils import hash_password, verify_password
from app.models.user import User
from jose import jwt, JWTError
from datetime import datetime, timedelta

router = APIRouter(prefix="/auth", tags=["Auth"])

SECRET_KEY = "your-secret-key"
ALGORITHM = "HS256"

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SENDER_EMAIL = "vaishnavisolanki76@gmail.com" 
SENDER_PASSWORD = "ysaahzqtxoihvasd" 

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# Memory store for forgot password OTPs
RESET_OTP_STORE = {}

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def create_token(data: dict):
    data.update({"exp": datetime.utcnow() + timedelta(hours=24)})
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

# 🔐 Dependency: Token verify karke current user nikalne ke liye (Used by user.py)
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Could not validate credentials")
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user

# Helper function to send email
def send_custom_email(receiver_email: str, subject: str, body: str):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = SENDER_EMAIL
    msg["To"] = receiver_email

    try:
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, receiver_email, msg.as_string())
    except Exception as e:
        print(f"Failed to send email: {e}")
        raise HTTPException(status_code=500, detail="Failed to send email service")


@router.post("/register")
def register(username: str, email: str, password: str, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    random_otp = str(random.randint(100000, 999999))
    
    new_user = User(
        username=username,
        email=email,
        hashed_password=hash_password(password),
        is_verified=False,
        otp=random_otp,
        profile_image_path=None # Naye user ke liye default khali rahega
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    send_custom_email(email, "Expense Tracker - Verify Your Account", f"Your OTP code is: {random_otp}")
    return {"message": "OTP sent to your email. Please verify your account."}


@router.post("/verify-otp")
def verify_otp(email: str, otp: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if user.otp != otp:
        raise HTTPException(status_code=400, detail="Invalid OTP code")
    
    user.is_verified = True
    user.otp = None
    db.commit()
    
    return {"message": "Account verified successfully! You can now log in."}


@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Wrong email or password")
    
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Please verify your account via OTP first")
        
    token = create_token({"sub": user.email})
    
    # 🌟 Profile Image checking block
    image_url = f"http://127.0.0.1:8000/{user.profile_image_path}" if hasattr(user, 'profile_image_path') and user.profile_image_path else None

    return {
        "access_token": token, 
        "token_type": "bearer",
        "profile_image_url": image_url
    }


@router.post("/forgot-password", tags=["Password Reset"])
def forgot_password(email: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="This email is not registered!")

    reset_otp = str(random.randint(100000, 999999))
    RESET_OTP_STORE[email] = reset_otp

    send_custom_email(
        email, 
        "Expense Tracker - Password Reset OTP", 
        f"Hello, Use this OTP to reset your password: {reset_otp}\nThis code is valid for 10 minutes."
    )
    return {"message": "Password reset OTP has been sent to your email successfully!"}


@router.post("/reset-password", tags=["Password Reset"])
def reset_password(email: str, otp: str, new_password: str, db: Session = Depends(get_db)):
    if email not in RESET_OTP_STORE or RESET_OTP_STORE[email] != otp:
        raise HTTPException(status_code=400, detail="Invalid OTP or Email!")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found!")

    user.hashed_password = hash_password(new_password)
    db.commit()

    del RESET_OTP_STORE[email]
    return {"message": "Your password has been reset successfully! You can now login with your new password."}