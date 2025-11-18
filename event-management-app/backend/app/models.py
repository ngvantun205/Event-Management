import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from .database import Base
import enum

class GuestStatus(str, enum.Enum):
    PENDING = "Chưa phản hồi"
    ACCEPTED = "Đồng ý"
    DECLINED = "Từ chối"

class Guest(Base):
    __tablename__ = "guests"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    position = Column(String)
    organization = Column(String)
    phone = Column(String, unique=True, index=True)
    
    invitation = relationship("Invitation", back_populates="guest", uselist=False, cascade="all, delete-orphan")

class Invitation(Base):
    __tablename__ = "invitations"
    id = Column(Integer, primary_key=True, index=True)
    guest_id = Column(Integer, ForeignKey("guests.id"))
    qr_code = Column(String, unique=True)
    
    # DÒNG NÀY ĐƯỢC KHÔI PHỤC LẠI
    human_readable_code = Column(String, unique=True, index=True)
    
    rsvp_status = Column(Enum(GuestStatus), default=GuestStatus.PENDING)
    checkin_time = Column(DateTime, nullable=True)
    
    guest = relationship("Guest", back_populates="invitation")