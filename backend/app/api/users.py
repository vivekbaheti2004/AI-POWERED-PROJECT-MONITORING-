from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, User
from app.schemas import UserCreate, UserOut
from app.core.security import hash_password, require_roles


router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), user=Depends(require_roles("Administrator"))):
    return db.query(User).all()


@router.post("", response_model=UserOut)
def create_user(
    request: UserCreate,
    db: Session = Depends(get_db),
    actor=Depends(require_roles("Administrator")),
):
    if request.role not in {"Administrator", "Project Manager", "Decision Maker"}:
        raise HTTPException(status_code=422, detail="Invalid role")
    if db.query(User).filter(User.email == request.email).first():
        raise HTTPException(status_code=409, detail="Email already exists")
    user = User(
        email=request.email,
        full_name=request.full_name,
        hashed_password=hash_password(request.password),
        role=request.role,
    )
    db.add(user)
    db.flush()
    db.add(AuditLog(actor_email=actor.email, action="create_user", resource_type="user", resource_id=user.id))
    db.commit()
    db.refresh(user)
    return user
