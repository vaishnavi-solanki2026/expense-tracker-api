from sqlalchemy import Column, Integer, String, Boolean
from app.database.db import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)  # Changed from password to hashed_password
    
    # New columns for OTP verification
    is_verified = Column(Boolean, default=False)
    otp = Column(String, nullable=True)

    profile_image_path = Column(String, nullable=True, default=None)