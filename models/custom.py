from pydantic import BaseModel, EmailStr, Field
from datetime import datetime

class CustomUserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(..., min_length=6)
    created_at: datetime


class CustomUserUpdate(BaseModel):
    username: str | None = Field(None, min_length=3, max_length=50)
    email: EmailStr | None = None
    password: str | None = Field(None, min_length=6)
    updated_at: datetime | None = None


class CustomUserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)


class CustomUser(BaseModel):
    user_id: int
    username: str
    email: EmailStr
    created_at: datetime
    updated_at: datetime | None = None

    class Config:
        # orm_mode = True
        from_attributes = True


class CustomUserInDB(CustomUser):
    hashed_password: str


class CustomUserResponse(CustomUser):
    pass




