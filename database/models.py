from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class AdminUser(Base):
    __tablename__ = 'admin_users'
    id = Column(Integer, primary_key=True)
    tg_id = Column(Integer, unique=True, nullable=False)
    name = Column(String)

class Concert(Base):
    __tablename__ = 'concerts'
    id = Column(Integer, primary_key=True)
    name = Column(String)
    date = Column(String)

class Row(Base):
    __tablename__ = 'rows'
    id = Column(Integer, primary_key=True)
    concert_id = Column(Integer, ForeignKey('concerts.id'))
    number = Column(Integer)
    seats = relationship("Seat", back_populates="row")

class Seat(Base):
    __tablename__ = 'seats'
    id = Column(Integer, primary_key=True)
    row_id = Column(Integer, ForeignKey('rows.id'))
    number = Column(Integer)
    is_booked = Column(Boolean, default=False)
    booked_by_name = Column(String, nullable=True)
    row = relationship("Row", back_populates="seats")

class Ticket(Base):
    __tablename__ = 'tickets'
    id = Column(Integer, primary_key=True)
    seat_id = Column(Integer, ForeignKey('seats.id'))
    qr_code = Column(String, unique=True, index=True) # INDEX qo'shildi (tezlik uchun)
    is_used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    seat = relationship("Seat")