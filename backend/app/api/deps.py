from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from app.core.security import decode_access_token
from app.database import connect, as_dict

bearer = HTTPBearer()


def current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        payload = decode_access_token(credentials.credentials)
        uid = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError, TypeError):
        raise HTTPException(401, "Invalid or expired access token", headers={"WWW-Authenticate": "Bearer"})
    with connect() as db:
        user = as_dict(db.execute("SELECT id,email,full_name,role,created_at FROM users WHERE id=?", (uid,)).fetchone())
    if not user:
        raise HTTPException(401, "Account is unavailable")
    return user


def admin_user(user=Depends(current_user)):
    if user["role"] != "admin":
        raise HTTPException(403, "Admin access required")
    return user
