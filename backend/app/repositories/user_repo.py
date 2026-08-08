from sqlalchemy.orm import Session
from app.db.models.user import User
import uuid


class UserRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str):
        return self.db.query(User).filter(User.email == email.lower()).first()

    def get_by_id(self, user_id):
        if isinstance(user_id, str):
            user_id = uuid.UUID(user_id)
        return self.db.query(User).filter(User.id == user_id).first()

    def create(self, data: dict) -> User:
        data = dict(data)
        if "email" in data:
            data["email"] = data["email"].lower()
        user = User(**data)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_all(self):
        return self.db.query(User).all()
