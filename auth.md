# FastAPI JWT Authentication Notes (Reference)

> These notes focus on **FastAPI-specific concepts and syntax** used while implementing JWT authentication. Authentication logic/flow is intentionally omitted.

---

# Packages Used

Install:

```bash
pip install python-jose passlib[bcrypt] python-multipart
```

If using `passlib`, use a compatible bcrypt version:

```bash
pip install bcrypt==4.0.1
```

---

## Package Roles

| Package | Purpose |
|---------|----------|
| FastAPI | Web framework |
| SQLAlchemy | Database ORM |
| passlib | Password hashing & verification |
| bcrypt | Hashing algorithm used by passlib |
| python-jose | JWT encode/decode |
| python-multipart | Required when working with forms (not needed for JSON bodies but commonly installed) |
| pydantic | Request/Response validation |

---

# Password Hashing

```python
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)
```

## CryptContext

Creates a password hashing configuration.

```python
schemes=["bcrypt"]
```

Uses bcrypt as the hashing algorithm.

```python
deprecated="auto"
```

Automatically migrates hashes if the algorithm changes in future.

---

## Hash Password

```python
def hash_password(password: str):
    return pwd_context.hash(password)
```

Returns a hashed password.

Example:

```
0000
```

↓

```
$2b$12$h4sd8.....
```

---

## Verify Password

```python
def verify_password(
    plain_password: str,
    hashed_password: str
):
    return pwd_context.verify(
        plain_password,
        hashed_password
    )
```

Returns

```python
True
```

or

```python
False
```

---

# JWT

```python
from jose import jwt
```

Used for

- Encoding JWT
- Decoding JWT

---

## Constants

```python
SECRET_KEY = "mysecretkey123"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
```

| Constant | Purpose |
|-----------|----------|
| SECRET_KEY | Used to sign JWT |
| ALGORITHM | Encryption algorithm |
| ACCESS_TOKEN_EXPIRE_MINUTES | Token expiry |

---

## Create JWT

```python
def create_access_token(data: dict):

    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({
        "exp": expire
    })

    return jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )
```

### Important

The payload can contain anything.

Example

```python
{
    "sub": user.username
}
```

or

```python
{
    "id": user.id
}
```

or

```python
{
    "role": "admin"
}
```

---

## Verify JWT

```python
def verify_access_token(token: str):

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        return payload

    except JWTError:
        return None
```

Returns decoded payload.

Example

```python
{
    "sub": "roopesh",
    "exp": ....
}
```

Returns

```python
None
```

if token is invalid or expired.

---

# FastAPI Dependency Injection

One of FastAPI's most important features.

Syntax:

```python
Depends(function_name)
```

FastAPI executes the dependency before calling the route.

Example

```python
db: Session = Depends(get_db)
```

FastAPI internally does something similar to

```python
db = get_db()

register(db)
```

No need to manually create or close sessions.

---

# Database Dependency

```python
def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()
```

Used as

```python
db: Session = Depends(get_db)
```

FastAPI

- Creates database session
- Passes it into the route
- Automatically closes it after request

---

# Request Data in FastAPI

FastAPI decides where data comes from based on parameter type.

| Parameter | Source |
|------------|---------|
| int / str / bool / float | Query Parameters |
| Pydantic Model | Request Body |
| Cookie() | Cookies |
| Header() | Headers |
| Path() | URL Parameters |
| Depends() | Dependency |

---

## Primitive Types → Query Parameters

```python
@app.post("/register")
def register(
    username: str,
    password: str
):
```

FastAPI expects

```
POST /register?username=abc&password=123
```

---

## Pydantic Model → Request Body

```python
from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str
```

Used as

```python
@app.post("/login")
def login(data: LoginRequest):
```

Request

```json
{
    "username":"roopesh",
    "password":"0000"
}
```

---

# Response Object

Import

```python
from fastapi import Response
```

FastAPI injects the Response object.

Example

```python
def login(
    response: Response
):
```

Useful for

- Cookies
- Headers
- Status Codes

---

# Setting Cookie

```python
response.set_cookie(
    key="access_token",
    value=token,
    httponly=True,
    secure=False,
    samesite="lax"
)
```

### Parameters

| Parameter | Purpose |
|-----------|----------|
| key | Cookie name |
| value | JWT token |
| httponly | JavaScript cannot access cookie |
| secure | Sends cookie only over HTTPS |
| samesite | CSRF protection policy |

Browser automatically stores this cookie.

---

# Reading Cookie

```python
from fastapi import Cookie
```

Syntax

```python
access_token: str = Cookie(None)
```

FastAPI automatically reads

```
Cookie:
access_token=eyJ....
```

and injects

```python
access_token
```

into the function.

Equivalent concept:

| Syntax | Reads From |
|---------|------------|
| Query() | Query Params |
| Body() | Request Body |
| Header() | Headers |
| Cookie() | Cookies |

---

# Current User Dependency

```python
def get_current_user(

    access_token: str = Cookie(None),

    db: Session = Depends(get_db)

):
```

Notice this dependency itself has another dependency.

```
get_current_user()

↓

Depends(get_db)

↓

Database Session
```

Dependencies can depend on other dependencies.

---

Inside

```python
payload = verify_access_token(access_token)
```

Decode JWT.

Extract username.

```python
username = payload["sub"]
```

Find user.

```python
user = db.query(User).filter(
    User.username == username
).first()
```

Return

```python
user
```

---

# Protected Routes

Example

```python
@app.get("/me")
def me(
    user: User = Depends(get_current_user)
):
    return user
```

This alone protects the route.

---

Why?

FastAPI internally behaves similar to

```python
user = get_current_user()

me(user)
```

If

```python
get_current_user()
```

raises

```python
HTTPException(401)
```

FastAPI immediately returns

```
401 Unauthorized
```

and

```python
me()
```

never executes.

---

This is conceptually similar to Express middleware.

Express

```javascript
app.get(
    "/me",
    authMiddleware,
    controller
)
```

FastAPI

```python
@app.get("/me")
def me(
    user: User = Depends(get_current_user)
)
```

---

# Logout

Deleting cookie

```python
@app.post("/logout")
def logout(
    response: Response
):

    response.delete_cookie(
        "access_token"
    )

    return {
        "message":"Logged Out"
    }
```

Deletes cookie from browser.

---

# Common FastAPI Authentication Syntax

### Database Dependency

```python
db: Session = Depends(get_db)
```

---

### Request Body

```python
data: LoginRequest
```

---

### Read Cookie

```python
access_token: str = Cookie(None)
```

---

### Protected Route

```python
user: User = Depends(get_current_user)
```

---

### Set Cookie

```python
response.set_cookie(...)
```

---

### Delete Cookie

```python
response.delete_cookie(...)
```

---

### Raise Authentication Error

```python
raise HTTPException(
    status_code=401,
    detail="Invalid Token"
)
```

---

# Key FastAPI Takeaways

- Primitive types (`str`, `int`, `bool`, `float`) are treated as **query parameters** by default.
- Use **Pydantic models** to receive JSON request bodies.
- `Depends()` is FastAPI's dependency injection system and is commonly used for database sessions and authentication.
- `Cookie()` automatically extracts a named cookie from the incoming request.
- `Response` is injected by FastAPI and lets you set or delete cookies.
- A dependency (such as `get_current_user`) can itself use other dependencies (such as `get_db`).
- Adding `user: User = Depends(get_current_user)` to a route automatically protects it because the dependency executes before the route handler.