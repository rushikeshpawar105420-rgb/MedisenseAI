import uuid
from sqlalchemy.orm import Session
from app.db.models.appointment import Appointment


class AppointmentRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_doctor(self, doctor_id):
        if isinstance(doctor_id, str):
            doctor_id = uuid.UUID(doctor_id)
        return (
            self.db.query(Appointment)
            .filter(Appointment.doctor_id == doctor_id)
            .order_by(Appointment.date.asc(), Appointment.time.asc())
            .all()
        )