
import uuid
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.db.models.instruction import Instruction


class InstructionRepo:
    def __init__(self, db: Session):
        self.db = db

    def create(self, data: dict) -> Instruction:
        instruction = Instruction(**data)
        self.db.add(instruction)
        self.db.commit()
        self.db.refresh(instruction)
        return instruction

    def get_by_recipient_role(self, role: str):
        return (
            self.db.query(Instruction)
            .filter(Instruction.recipient_role == role)
            .order_by(Instruction.created_at.desc())
            .all()
        )

    def mark_read(self, instruction_id):
        if isinstance(instruction_id, str):
            instruction_id = uuid.UUID(instruction_id)
        instruction = (
            self.db.query(Instruction).filter(Instruction.id == instruction_id).first()
        )
        if not instruction:
            return None
        if instruction.read_at is None:
            instruction.read_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(instruction)
        return instruction