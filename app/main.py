from fastapi import FastAPI, Depends
from fastapi.security import OAuth2PasswordBearer
from app.database.db import engine, Base 
from app.models.user import User
from app.models.transaction import Transaction  
from app.routes.transaction import router as transaction_router, reports_router

# ✅ Import the specific routers directly from their files
from app.routes.auth import router as auth_router
from app.routes.user import router as user_router
from app.routes.transaction import router as transaction_router

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

app = FastAPI(
    title="Expense Tracker API",
    swagger_ui_parameters={"persistAuthorization": True}  # keeps token saved
)

# ✅ Include them using their unique imported names
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(transaction_router)
app.include_router(reports_router)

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