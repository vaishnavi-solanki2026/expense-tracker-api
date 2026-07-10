import os
from fastapi import FastAPI, Depends
from fastapi.security import OAuth2PasswordBearer
from fastapi.staticfiles import StaticFiles  # 🌟 Static files access karne ke liye import
from app.database.db import engine, Base 
from app.models.user import User
from app.models.transaction import Transaction  

from app.routes.auth import router as auth_router
from app.routes.user import router as user_router
from app.routes.transaction import router as transaction_router, reports_router

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

app = FastAPI(
    title="Expense Tracker API",
    swagger_ui_parameters={"persistAuthorization": True}  # keeps token saved
)

# 📂 Static directory path check/create karne ke liye
if not os.path.exists("static"):
    os.makedirs("static")

# 🌟 SABSE ZAROORI LINE: Taaki aapki profile pics ka folder web par accessible ho jaye
app.mount("/static", StaticFiles(directory="static"), name="static")

# Routers include karein
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(transaction_router)

app.include_router(
    reports_router, 
    dependencies=[Depends(oauth2_scheme)]
)

@app.get("/")
def read_root():
    return {"message": "Expense Tracker API is running 🚀"}

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)