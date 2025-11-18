from pydantic import BaseModel
from typing import Optional, List
import datetime
from .models import GuestStatus

class GuestBase(BaseModel):
    full_name: str
    email: str
    position: Optional[str] = None
    organization: Optional[str] = None
    phone: str

class GuestCreate(GuestBase):
    pass

class Guest(GuestBase):
    id: int
    
    class Config:
        from_attributes = True

class Invitation(BaseModel):
    id: int
    guest_id: int
    qr_code: str
    
    # DÒNG NÀY ĐƯỢC KHÔI PHỤC LẠI
    human_readable_code: str

    rsvp_status: GuestStatus
    checkin_time: Optional[datetime.datetime] = None
    guest: Guest

    class Config:
        from_attributes = True
        
class RsvpUpdate(BaseModel):
    status: GuestStatus

class CheckInStatus(BaseModel):
    status: str
    message: str
    guest_info: Optional[Guest] = None

class ReportSummary(BaseModel):
    total_guests: int
    pending_rsvp: int
    accepted_rsvp: int
    declined_rsvp: int
    checked_in: int