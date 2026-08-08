"""
Auth dependencies
==================
FastAPI dependency callables used to protect routers:
  - get_current_user   : decode JWT -> load User, 401 if invalid/expired/inactive
  - require_role(*roles): 403 if the current user's role isn't in `roles`
  - require_ward_access : for NURSE role, restrict patient access to their own ward
                           (DOCTOR / ADMIN bypass the ward check)

These are intentionally kept separate from app/core/security.py (which only
knows about hashing/JWTs, not the DB) so security.py stays framework/DB free.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, JWTError
from app.db.base import get_db
from app.db.models.user import User, UserRole
from app.repositories.user_repo import UserRepo

# tokenUrl is only used by the OpenAPI docs "Authorize" button; the frontend
# calls /api/auth/login directly with JSON, not this form-encoded flow.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if token is None:
        raise credentials_exception

    try:
        payload = decode_access_token(token)
    except JWTError:
        raise credentials_exception

    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception

    user = UserRepo(db).get_by_id(user_id)
    if user is None:
        raise credentials_exception
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Account is disabled")

    return user


def require_role(*roles: UserRole):
    """Dependency factory: 403 unless current_user.role is one of `roles`."""

    def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(r.value for r in roles)}",
            )
        return current_user

    return _check


def require_ward_access(patient_ward: str, current_user: User) -> None:
    """
    Raise 403 if `current_user` is a NURSE scoped to a different ward than
    `patient_ward`. DOCTOR and ADMIN always have full access. Call this
    from inside a route handler once the patient's ward is known.
    """
    if current_user.role == UserRole.NURSE:
        if not current_user.ward or current_user.ward != patient_ward:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized for this patient's ward",
            )
