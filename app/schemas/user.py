from pydantic import BaseModel, EmailStr, Field

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=4, max_length=72)
    username: str | None = Field(None, max_length=100)

class Login(BaseModel):
    email: str
    password: str    

class Token(BaseModel):
    access_token: str
    token_type: str    