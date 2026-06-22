from fastapi import FastAPI
from sqlmodel import select, Session
from models.user import User
import bcrypt
from database import engine
from schemas.user import Signup
from schemas.user import Login
from jose import jwt

app = FastAPI()

ALGORITHM = "HS256"
SECRET_KEY = "jshfbjh3487"


def create_token(email, user_id):
    payload = {"email": email, "user_id": user_id}
    token = jwt.encode(payload, SECRET_KEY, ALGORITHM)
    return token


def verify_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except:
        return None


@app.post("/signup")
def signup(user: Signup):
    with Session(engine) as session:
        statement = select(User).where(User.email == user.email)
        found_user = session.exec(statement).first()

        if found_user:
            return {"message": "signup not possible"}
        hashed_password = bcrypt.hashpw(
            user.password.encode(), bcrypt.gensalt()
        ).decode()
        new_user = User(
            username=user.username, email=user.email, password=hashed_password
        )
        session.add(new_user)
        session.commit()
        return {"message": "detaild addedd successfully"}


@app.post("/login")
def login(user: Login):
    with Session(engine) as session:
        statement = select(User).where(User.email == user.email)
        found_user = session.exec(statement).first()

        if not found_user:
            return {"message": "user not found"}

        if not bcrypt.checkpw(
            user.password.encode(), found_user.password.encode()
        ):  # plain pass,hashed pass
            return {"message": "login failed"}

        token = create_token(found_user.email, found_user.id)
        return {"message": "login successful", "token": token}
