from datetime import datetime, timedelta
from typing import Optional, Dict

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from pydantic import BaseModel

# In production, load from environment variables
SECRET_KEY = "change-this-secret-key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


class User(BaseModel):
    username: str
    email: str
    full_name: str
    disabled: bool = False


class UserInDB(User):
    hashed_password: str


# Demo user store. Replace with a real DB for production.
fake_users_db: Dict[str, Dict] = {
    "demo": {
        "username": "demo",
        "email": "demo@example.com",
        "full_name": "Demo User",
        "hashed_password": pwd_context.hash("demo1234"),
        "disabled": False,
    }
}


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_user(db: Dict[str, Dict], username: str) -> Optional[UserInDB]:
    user_dict = db.get(username)
    if user_dict:
        return UserInDB(**user_dict)
    return None

def get_user_by_email(db: Dict[str, Dict], email: str) -> Optional[UserInDB]:
    for entry in db.values():
        if entry.get("email") == email:
            return UserInDB(**entry)
    return None


def authenticate_user(fake_db: Dict[str, Dict], username_or_email: str, password: str) -> Optional[UserInDB]:
    # Try username first, then email
    user = get_user(fake_db, username_or_email) or (
        get_user_by_email(fake_db, username_or_email) if "@" in username_or_email else None
    )
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = get_user(fake_users_db, username=username)
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


# Registration helpers (demo-only, in-memory)
def user_exists(username: str) -> bool:
    return username in fake_users_db


def create_user(username: str, password: str, email: str = "", full_name: str = "") -> UserInDB:
    if user_exists(username):
        raise ValueError("Username already exists")
    if not username or not password:
        raise ValueError("Username and password are required")
    if len(password) > 72:
        # bcrypt limit; keep consistent with passlib validation
        raise ValueError("Password too long; must be 72 characters or fewer")
    hashed = pwd_context.hash(password)
    entry = {
        "username": username,
        "email": email,
        "full_name": full_name or username,
        "hashed_password": hashed,
        "disabled": False,
    }
    fake_users_db[username] = entry
    return UserInDB(**entry)
