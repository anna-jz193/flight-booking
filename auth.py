from contextlib import closing
from datetime import datetime, timezone
from security import create_access_token, decode_access_token
from fastapi import APIRouter, Depends, HTTPException
from mysql.connector import Error, IntegrityError, errorcode
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr
from pwdlib import PasswordHash

from database import get_connection

from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError


router = APIRouter(prefix="/auth", tags=["Authentication"])
bearer_scheme = HTTPBearer(auto_error=False)
password_hasher = PasswordHash.recommended()
DUMMY_PASSWORD_HASH = password_hasher.hash(
    "dummy-password-not-an-account"
)


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=12, max_length=128)
    display_name: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"\S",
    )


class UserPublic(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    role: str


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str



@router.post("/register", status_code=201, response_model=UserPublic)
def register(payload: RegisterRequest):
    email = str(payload.email).lower()
    display_name = payload.display_name.strip()
    hashed_password = password_hasher.hash(
        payload.password.get_secret_value()
    )
    created_at_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    query = """
        INSERT INTO users (
            email,
            password_hash,
            display_name,
            created_at_utc
        )
        VALUES (%s, %s, %s, %s)
    """

    with closing(get_connection()) as connection:
        try:
            with closing(connection.cursor()) as cursor:
                cursor.execute(
                    query,
                    (
                        email,
                        hashed_password,
                        display_name,
                        created_at_utc,
                    ),
                )
                user_id = cursor.lastrowid

            connection.commit()

        except IntegrityError as exc:
            connection.rollback()

            if exc.errno == errorcode.ER_DUP_ENTRY:
                raise HTTPException(
                    status_code=409,
                    detail="Email already registered",
                ) from exc

            raise

        except Error:
            connection.rollback()
            raise

    return {
        "id": user_id,
        "email": email,
        "display_name": display_name,
        "role": "CUSTOMER",
    }


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    email = str(payload.email).lower()

    query = """
        SELECT id, password_hash
        FROM users
        WHERE email = %s
    """

    with closing(get_connection()) as connection:
        with closing(connection.cursor(dictionary=True)) as cursor:
            cursor.execute(query, (email,))
            user = cursor.fetchone()

    stored_hash = (
        user["password_hash"]
        if user is not None
        else DUMMY_PASSWORD_HASH
    )

    password_matches = password_hasher.verify(
        payload.password.get_secret_value(),
        stored_hash,
    )

    if user is None or not password_matches:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "access_token": create_access_token(user["id"]),
        "token_type": "bearer",
    }



def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    credentials_error = HTTPException(
        status_code=401,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise credentials_error

    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload["sub"])
    except (InvalidTokenError, ValueError, TypeError, KeyError) as exc:
        raise credentials_error from exc

    query = """
        SELECT id, email, display_name, role
        FROM users
        WHERE id = %s
    """

    with closing(get_connection()) as connection:
        with closing(connection.cursor(dictionary=True)) as cursor:
            cursor.execute(query, (user_id,))
            user = cursor.fetchone()

    if user is None:
        raise credentials_error

    return user


@router.get("/me", response_model=UserPublic)
def read_me(current_user: dict = Depends(get_current_user)):
    return current_user