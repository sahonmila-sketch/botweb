from sqlalchemy import Column, Integer, String, Float, ForeignKey, Boolean, DateTime
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()

class Concert(Base):
    __tablename__ = "concerts"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    photo_id = Column(String)
    hall_photo_id = Column(String)
    day = Column(String)
    month = Column(String)
    year = Column(String)
    time = Column(String)

class Row(Base):
    __tablename__ = "rows"
    id = Column(Integer, primary_key=True)
    number = Column(Integer)
    price = Column(Float)
    total_seats = Column(Integer)
    
    seats = relationship("Seat", back_populates="row", cascade="all, delete-orphan")

class Seat(Base):
    __tablename__ = "seats"
    id = Column(Integer, primary_key=True)
    row_id = Column(Integer, ForeignKey("rows.id"))
    number = Column(Integer)
    is_booked = Column(Boolean, default=False)
    booked_by_name = Column(String, nullable=True)
    
    row = relationship("Row", back_populates="seats")
    ticket = relationship("Ticket", back_populates="seat", uselist=False)

class Ticket(Base):
    __tablename__ = "tickets"
    id = Column(Integer, primary_key=True)
    seat_id = Column(Integer, ForeignKey("seats.id"))
    qr_code = Column(String, unique=True)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    
    seat = relationship("Seat", back_populates="ticket")
