
from groq import Groq


from main.config import GROQ_API_KEY, JWT_SECRET_KEY

from main.database import pool

from main.logging_config import logger

from main.exceptions import unexpected_exception_handler



import psycopg
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field

from typing import Literal


#from database import connection

from pwdlib import PasswordHash

from contextlib import asynccontextmanager


import jwt
from datetime import datetime, timezone, timedelta

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler

password_hash = PasswordHash.recommended()

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY was not found in .env")

print("Groq API key loaded:", bool(GROQ_API_KEY))


if not JWT_SECRET_KEY:
    raise ValueError("JWT_SECRET_KEY not found!")


# 2. Initialize Groq client
client = Groq(api_key=GROQ_API_KEY)

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Open database connection pool
    pool.open()

    logger.info("Database connection pool opened")

    yield

    # Close database connection pool
    pool.close()

    logger.info("Database connection pool closed")

# 3. Initialize FastAPI
app = FastAPI(lifespan=lifespan)

app.add_exception_handler(
    Exception,
    unexpected_exception_handler
)

security = HTTPBearer()

limiter = Limiter(key_func=get_remote_address)

app.state.limiter = limiter

app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)


# 4. Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=10000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage]
    conversation_id: int | None = None

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


def create_access_token(user_id: int):

    payload = {
        "sub": str(user_id),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30)
    }

    token = jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm="HS256"
    )

    return token

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=["HS256"]
        )

        user_id = payload.get("sub")

        if user_id is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid token"
            )

        return int(user_id)

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=401,
            detail="Token has expired"
        )

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

# 6. Home endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to my AI chatbot"
    }


# 7. Test Groq connection
@app.get("/test-groq")
def test_groq():

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "user",
                    "content": "Explain Python in one sentence."
                }
            ]
        )

        return {
            "answer": response.choices[0].message.content
        }

    except Exception as e:
        logger.exception("Groq API request failed")

        raise HTTPException(
            status_code=502,
            detail="AI service is temporarily unavailable"
        ) from e

@app.post("/chat")
@limiter.limit("20/minute")
def chat(request: Request, data: ChatRequest, user_id: int = Depends(get_current_user)):

    if not data.messages:
        raise HTTPException(
            status_code=400,
            detail="No messages provided"
        )
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            # Get the latest user message
            latest_message = data.messages[-1]

            # Create a new conversation if needed
            if data.conversation_id is None:

                cursor.execute(
                    """
                    INSERT INTO conversations (title, user_id)
                    VALUES (%s, %s)
                    RETURNING id
                    """,
                    (latest_message.content[:50], user_id)
                )

                conversation_id = cursor.fetchone()[0]
                connection.commit()

            else:
                conversation_id = data.conversation_id

                cursor.execute(
                    "SELECT id FROM conversations WHERE id = %s AND user_id = %s",
                    (conversation_id, user_id)
                )

                if cursor.fetchone() is None:
                    raise HTTPException(
                        status_code=404,
                        detail="Conversation not found"
                    )

            # Save the latest user message
            cursor.execute(
                """
                INSERT INTO messages (conversation_id, role, content)
                VALUES (%s, %s, %s)
                """,
                (
                    conversation_id,
                    latest_message.role,
                    latest_message.content
                )
            )

            connection.commit()

            # Send the complete conversation history to Groq
            conversation = [
                {
                    "role": msg.role,
                    "content": msg.content
                }
                for msg in data.messages
            ]

            try:
                response = client.chat.completions.create(
                    model="openai/gpt-oss-120b",
                    messages=conversation
                )

                bot_reply = response.choices[0].message.content

            except Exception as e:
                logger.exception("Groq API request failed")

                raise HTTPException(
                    status_code=502,
                    detail="AI service is temporarily unavailable"
                ) from e

            # Save the AI response
            cursor.execute(
                """
                INSERT INTO messages (conversation_id, role, content)
                VALUES (%s, %s, %s)
                """,
                (
                    conversation_id,
                    "assistant",
                    bot_reply
                )
            )

            connection.commit()

            logger.info(
                "Chat response generated for user ID %s",
                user_id
            )

            return {
                "conversation_id": conversation_id,
                "bot_reply": bot_reply
            }

        except HTTPException:
            raise

        finally:
            cursor.close()


@app.get("/test-db")
def test_db():
    with pool.connection() as connection:
        cursor = connection.cursor()

        cursor.execute("SELECT version()")

        result = cursor.fetchone()

        cursor.close()

        return {
            "database_version": result[0]
        }

    
@app.get("/conversations")
def get_conversations(user_id: int = Depends(get_current_user)):
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            cursor.execute(
                """
                SELECT id, title, created_at
                FROM conversations
                WHERE user_id = %s
                ORDER BY created_at DESC
                """,
                (user_id,)
            )

            rows = cursor.fetchall()

            return {
                "conversations": [
                    {
                        "id": row[0],
                        "title": row[1],
                        "created_at": row[2]
                    }
                    for row in rows
                ]
            }

        finally:
            cursor.close()
            
@app.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user)
):
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            # Step 1: Verify conversation ownership
            cursor.execute(
                """
                SELECT id
                FROM conversations
                WHERE id = %s AND user_id = %s
                """,
                (conversation_id, user_id)
            )

            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                )

            # Step 2: Retrieve messages only after ownership is verified
            cursor.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id = %s
                ORDER BY id
                """,
                (conversation_id,)
            )

            rows = cursor.fetchall()

            return {
                "conversation_id": conversation_id,
                "messages": [
                    {
                        "role": row[0],
                        "content": row[1]
                    }
                    for row in rows
                ]
            }

        finally:
            cursor.close()


@app.delete("/conversations/{conversation_id}")
def delete_conversation(
    conversation_id: int,
    user_id: int = Depends(get_current_user)
):
    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            # Verify ownership
            cursor.execute(
                """
                SELECT id
                FROM conversations
                WHERE id = %s AND user_id = %s
                """,
                (conversation_id, user_id)
            )

            if cursor.fetchone() is None:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                )

            # Delete messages
            cursor.execute(
                "DELETE FROM messages WHERE conversation_id = %s",
                (conversation_id,)
            )

            # Delete conversation
            cursor.execute(
                "DELETE FROM conversations WHERE id = %s AND user_id = %s",
                (conversation_id, user_id)
            )

            connection.commit()

            return {"message": "Conversation deleted successfully"}

        except HTTPException:
            connection.rollback()
            raise

        finally:
            cursor.close()


@app.post("/register")
@limiter.limit("5/minute")
def register(request: Request, data: RegisterRequest):

    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            # Hash the password
            hashed_password = password_hash.hash(data.password)

            # Save the user in PostgreSQL
            cursor.execute(
                """
                INSERT INTO users (email, password_hash)
                VALUES (%s, %s)
                RETURNING id
                """,
                (data.email, hashed_password)
            )

            user_id = cursor.fetchone()[0]

            connection.commit()

            logger.info("New user registered: ID %s", user_id)

        except psycopg.errors.UniqueViolation:
            connection.rollback()

            raise HTTPException(
                status_code=400,
                detail="Email already registered"
            )

        except psycopg.errors.UniqueViolation:
            connection.rollback()

            logger.warning("Registration failed: duplicate email")

            raise HTTPException(
                status_code=400,
                detail="Email already registered"
            )

        finally:
            cursor.close()

@app.post("/login")
@limiter.limit("5/minute")
def login(request: Request, data: LoginRequest):

    with pool.connection() as connection:
        cursor = connection.cursor()

        try:
            # Find the user using email
            cursor.execute(
                "SELECT id, password_hash FROM users WHERE email = %s",
                (data.email,)
            )

            user = cursor.fetchone()

            # Check whether user exists
            if user is None:
                raise HTTPException(
                    status_code=401,
                    detail="Invalid email or password"
                )

            user_id = user[0]
            stored_hash = user[1]

            # Verify entered password
            if not password_hash.verify(data.password, stored_hash):
                raise HTTPException(
                    status_code=401,
                    detail="Invalid email or password"
                )

            access_token = create_access_token(user_id)

            logger.info("User logged in: ID %s", user_id)

            return {
                "access_token": access_token,
                "token_type": "bearer"
            }

        finally:
            cursor.close()

@app.get("/profile")
def profile(user_id: int = Depends(get_current_user)):
    return {
        "message": "You are authenticated",
        "user_id": user_id
    }

