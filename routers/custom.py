from fastapi import APIRouter, Depends, HTTPException, status
from typing import Annotated
from models.custom import (
    CustomUser, 
    CustomUserCreate, 
    CustomUserUpdate
)
from auth.user import (
    create_user, 
    login_user, 
    update_user,
    get_current_user,
    OAuth2PasswordRequestForm
)

router = APIRouter(
    tags=["Custom User Management"],
    prefix="/custom"
)


@router.post(f"/register")
def register_user(user: CustomUserCreate):
    created_user = create_user(user)
    return {"message": "User registered successfully", "user": created_user}


# @router.post(f"/login")
# def login_user_endpoint(credentials: CustomUserLogin):
#     email = credentials.email
#     password = credentials.password
#     user = login_user(email, password)
#     if user:
#         token = user.get("access_token")
#         return {"message": "Login successful", "access_token": token, "token_type": "bearer"}
#     else:
#         raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid email or password")


@router.post(f"/login")
def login_user_endpoint(form_data: Annotated[OAuth2PasswordRequestForm, Depends()]):
    email = form_data.username
    password = form_data.password
    user = login_user(email, password)
    if user:
        token = user.get("access_token")
        return {"message": "Login successful", "access_token": token, "token_type": "bearer"}
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid email or password")


@router.put(f"/update")
def update_user_endpoint(user_update: CustomUserUpdate, current_user: CustomUser = Depends(get_current_user)):
    updated_user = update_user(current_user.user_id, user_update)
    if updated_user:
        return {"message": "User updated successfully", "data": updated_user}
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")


@router.get(f"/me")
def get_current_user_endpoint(current_user: CustomUser = Depends(get_current_user)):
    return {"message": "Current user retrieved successfully", "data": current_user}