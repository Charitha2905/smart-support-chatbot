from fastapi import APIRouter, HTTPException
from app.core.security import create_access_token, hash_password, verify_password
from app.database import connect, as_dict
from app.schemas import RegisterRequest, LoginRequest

router = APIRouter(prefix="/api/auth", tags=["authentication"])


@router.post("/register", status_code=201)
def register(body: RegisterRequest):
    with connect() as db:
        try:
            cursor = db.execute("INSERT INTO users(email,full_name,password_hash) VALUES(?,?,?)",
                                (str(body.email).lower(), body.full_name.strip(), hash_password(body.password)))
        except Exception as exc:
            if "unique" in str(exc).lower():
                raise HTTPException(409, "An account with that email already exists")
            raise
        user = as_dict(db.execute("SELECT id,email,full_name,role,created_at FROM users WHERE id=?", (cursor.lastrowid,)).fetchone())
    return {"user": user, "access_token": create_access_token(user["id"], user["role"]), "token_type": "bearer"}


@router.post("/login")
def login(body: LoginRequest):
    with connect() as db:
        row = db.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (str(body.email),)).fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(401, "Email or password is incorrect", headers={"WWW-Authenticate": "Bearer"})
    user = as_dict(row)
    return {"user": {k: user[k] for k in ("id", "email", "full_name", "role", "created_at")},
            "access_token": create_access_token(user["id"], user["role"]), "token_type": "bearer"}
