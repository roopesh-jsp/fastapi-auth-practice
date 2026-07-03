from fastapi import FastAPI,Depends,Response,Cookie,HTTPException
from db import Base,engine,sessionLocal
from models import *
from sqlalchemy.orm import Session

#authentication
from auth import hash_password,verify_access_token,create_access_token,verify_password


#creating tables
Base.metadata.create_all(bind=engine)

app=FastAPI()

def get_db():
    db=sessionLocal()
    try:
        yield db
    finally:
        db.close()


#routes
@app.get("/")
def read_root(db:Session=Depends(get_db)):
    products=db.query(Product).all()
    return products


#### register route getting details from query params (primitive data types)
@app.post("/register")
def register(username: str, password: str, db: Session = Depends(get_db)): # primitive data types measn query params only
    # db = sessionLocal()
    try:
        user = User(
            username=username,
            password=hash_password(password)
        )

        db.add(user)
        db.commit()

        return {"message": "User created successfully"}

    finally:
        db.close()


#### login route getting details from req body (Have to use pydantic model)
from pydantic import BaseModel

class LoginRequest(BaseModel):
    username: str
    password: str

@app.post("/login")
def login( data: LoginRequest,response:Response, db: Session = Depends(get_db)):

    # db = sessionLocal()

    try:
        user = db.query(User).filter(User.username == data.username).first()

        if user is None:
            return {"message": "Invalid username"}

        if not verify_password(data.password, user.password):
            return {"message": "Invalid password"}

        token = create_access_token(
            {"sub": user.username}
        )

        response.set_cookie(
            key="access_token",
            value=token,
            httponly=True,
            secure=False,      # True in production (HTTPS)
            samesite="lax"
        )

        return "Logged In"

    finally:
        db.close()

def get_current_user(
    access_token: str = Cookie(None), # tells FastAPI: "Read the cookie named access_token from the incoming request."
    db: Session = Depends(get_db)
):

    if access_token is None:
        raise HTTPException(
            status_code=401,
            detail="Not logged in"
        )

    payload = verify_access_token(access_token)

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid Token"
        )

    username = payload["sub"]

    user = db.query(User).filter(
        User.username == username
    ).first()

    return user

### protected route
@app.get("/me")
def me(user: User = Depends(get_current_user)): 
    return user

# When a request comes in: GET /me
# FastAPI does not call me() immediately.
# Instead, it sees: Depends(get_current_user)
# and thinks: "Before I call me(), I need to execute get_current_user()."

#### just add this parameter "user: User = Depends(get_current_user)" to make the route protected 

@app.post("/logout")
def logout(response: Response):

    response.delete_cookie("access_token")

    return {
        "message":"Logged Out"
    }

#init dummy data 
# def init_data():
#     db = sessionLocal()
#     try:
#         if db.query(Product).count() == 0:
#             p1 = Product(name="Laptop", price=55000)
#             p2 = Product(name="Mouse", price=800)

#             db.add_all([p1, p2])
#             db.commit()

#     finally:
#         db.close()

# init_data()