import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from app.models.user import User
from app.database.db import SessionLocal
from app.routes.auth import get_current_user

router = APIRouter(prefix="/users", tags=["Users"])

# DB dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 📂 Folder jahan users ki profile photos save hongi
USER_UPLOAD_DIR = "static/profile_pics"
os.makedirs(USER_UPLOAD_DIR, exist_ok=True)

# 🔥 Endpoint: Profile Image Upload karne ke liye
@router.post("/upload-profile-image")
async def upload_profile_image(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # 1. Validation: Check karne ke liye ki file image hi ho
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image (png/jpg/jpeg)!")

    # 2. Unique file name banayein user ki ID use karke (e.g., user_1.png)
    file_extension = os.path.splitext(file.filename)[1]
    filename = f"user_{current_user.id}{file_extension}"
    file_location = os.path.join(USER_UPLOAD_DIR, filename)

    # 3. File ko physically folder mein save karein
    contents = await file.read()
    with open(file_location, "wb") as f:
        f.write(contents)

    # 🌟 FIXED LINE: current_user ko active db session mein attach/merge karna taaki error na aaye
    active_user = db.merge(current_user)

    # 4. Database mein user ke row ko update karein
    active_user.profile_image_path = file_location
    db.commit()
    db.refresh(active_user)
    
    return {
        "message": "Profile image uploaded successfully!",
        "profile_image_url": f"http://127.0.0.1:8000/{file_location}"
    }