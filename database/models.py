from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey
)

from sqlalchemy.orm import relationship

from database.db import Base


class Machine(Base):
    __tablename__ = "machines"

    machine_id = Column(Integer, primary_key=True)
    model_type = Column(String)
    age = Column(Integer)
    status = Column(String)
    telemetry = relationship("Telemetry", back_populates="machine")


class Telemetry(Base):
    __tablename__ = "telemetry"
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    machine_id = Column(Integer, ForeignKey("machines.machine_id"))
    volt = Column(Float)
    rotate = Column(Float)
    pressure = Column(Float)
    vibration = Column(Float)
    machine = relationship("Machine", back_populates="telemetry")


class Failure(Base):
    __tablename__ = "failures"
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    machine_id = Column(Integer, ForeignKey("machines.machine_id"))
    failure_type = Column(String)


class Maintenance(Base):
    __tablename__ = "maintenance"
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    machine_id = Column(Integer, ForeignKey("machines.machine_id"))
    component = Column(String)


class ErrorEvent(Base):
    __tablename__ = "errors"
    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False)
    machine_id = Column(Integer, ForeignKey("machines.machine_id"))
    error_code = Column(String)
