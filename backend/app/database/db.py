import json
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from ..core.config import DATABASE_URL

class Base(DeclarativeBase):
    pass

class Prediction(Base):
    __tablename__ = "predictions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    drug_a: Mapped[str] = mapped_column(String(128)); drug_b: Mapped[str] = mapped_column(String(128)); cell_line: Mapped[str] = mapped_column(String(128))
    model_id: Mapped[str] = mapped_column(String(128)); config: Mapped[str] = mapped_column(String(64)); model: Mapped[str] = mapped_column(String(64))
    predicted: Mapped[float] = mapped_column(Float); lower: Mapped[float | None] = mapped_column(Float, nullable=True); upper: Mapped[float | None] = mapped_column(Float, nullable=True)
    observed: Mapped[float | None] = mapped_column(Float, nullable=True); in_training_data: Mapped[bool] = mapped_column(Boolean, default=False)
    payload: Mapped[str] = mapped_column(Text, default="{}")          # full JSON response, so history shows exactly what the user saw

    def to_dict(self):
        d = json.loads(self.payload or "{}"); d["id"] = self.id; d["created_at"] = self.created_at.isoformat(timespec="seconds"); return d

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

def init_db(): Base.metadata.create_all(engine)

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()
