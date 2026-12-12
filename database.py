# database.py

from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker

# 1. Connect to PostgreSQL
# Format: postgresql://username:password@localhost:5432/database_name
SQLALCHEMY_DATABASE_URL = "postgresql://vitalink_user:password123@localhost:5432/vitallink_db"

# 2. Set up the engine and session
engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Define the base class
Base = declarative_base()

# 4. Define the Tables
class VitalReading(Base):
    __tablename__ = "vital_readings"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String, index=True)
    device_id = Column(String)
    heart_rate = Column(Integer)
    spo2 = Column(Float)
    timestamp = Column(String)

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(String, index=True)
    device_id = Column(String)
    alert_type = Column(String)
    value = Column(Float)
    timestamp = Column(String)
    acknowledged = Column(Boolean, default=False)
    ack_time = Column(String, nullable=True)
    escalated = Column(Boolean, default=False)

# 5. Create the tables in the database
def init_db():
    Base.metadata.create_all(bind=engine)
