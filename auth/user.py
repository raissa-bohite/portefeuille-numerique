from models.custom import CustomUser, CustomUserCreate, CustomUserUpdate
from dependencies.helpers import (
    verify_password, 
    hash_password,
    create_access_token,
    decode_access_token
)
from dependencies.database import get_db_connection
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

auth2_scheme = OAuth2PasswordBearer(tokenUrl="/custom/login")

def get_current_user(token: str = Depends(auth2_scheme)) -> CustomUser:
    try:
        payload = decode_access_token(token)
        print(payload)
        user_id: int = payload.get("user_id")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        else:
            user = get_user_by_id(user_id)
            if user is None:
                raise HTTPException(status_code=401, detail="User not found")
            return user
        
    except Exception:
        raise HTTPException(status_code=403, detail="Not authorized to access this resource")


def create_user(user: CustomUserCreate) -> CustomUser:
    hashed_password = hash_password(user.password)
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (username, email, hashed_password, created_at) VALUES (?, ?, ?, ?)",
        (user.username, user.email, hashed_password, user.created_at),
    )
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    return CustomUser(
        user_id=user_id,
        username=user.username,
        email=user.email,
        created_at=user.created_at,
        updated_at=None,
    )

def login_user(email: str, password: str) -> CustomUser | None:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user_row = cursor.fetchone()
    conn.close()

    if user_row and verify_password(password, user_row["hashed_password"]):
        token_data = {"user_id": user_row["user_id"], "email": user_row["email"]}
        access_token = create_access_token(token_data)

        return {"access_token": access_token, "token_type": "bearer"}
    
    return None


def update_user(user_id: int, user_update: CustomUserUpdate) -> CustomUser | None:
    conn = get_db_connection()
    cursor = conn.cursor()

    # Fetch the existing user
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    existing_user = cursor.fetchone()

    if not existing_user:
        conn.close()
        return None

    # Prepare the updated values
    updated_username = user_update.username or existing_user["username"]
    updated_email = user_update.email or existing_user["email"]
    updated_password = hash_password(user_update.password) if user_update.password else existing_user["hashed_password"]
    updated_at = user_update.updated_at or existing_user["updated_at"]

    # Update the user in the database
    cursor.execute(
        "UPDATE users SET username = ?, email = ?, hashed_password = ?, updated_at = ? WHERE user_id = ?",
        (updated_username, updated_email, updated_password, updated_at, user_id),
    )
    conn.commit()
    conn.close()

    return CustomUser(
        user_id=user_id,
        username=updated_username,
        email=updated_email,
        created_at=existing_user["created_at"],
        updated_at=updated_at,
    )

def get_user_by_id(user_id: int) -> CustomUser | None:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user_row = cursor.fetchone()
    conn.close()

    if user_row:
        return CustomUser(
            user_id=user_row["user_id"],
            username=user_row["username"],
            email=user_row["email"],
            created_at=user_row["created_at"],
            updated_at=user_row["updated_at"],
        )
    
    return None


def get_user_by_email(email: str) -> CustomUser | None:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user_row = cursor.fetchone()
    conn.close()

    if user_row:
        return CustomUser(
            user_id=user_row["user_id"],
            username=user_row["username"],
            email=user_row["email"],
            created_at=user_row["created_at"],
            updated_at=user_row["updated_at"],
        )
    
    return None