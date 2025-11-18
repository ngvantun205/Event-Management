from sqlalchemy.orm import Session
from . import models, schemas
import uuid

# CRUD for Guests
def get_guest_by_phone(db: Session, phone: str):
    return db.query(models.Guest).filter(models.Guest.phone == phone).first()

def get_guest_by_email(db: Session, email: str):
    return db.query(models.Guest).filter(models.Guest.email == email).first()

def create_guest(db: Session, guest: schemas.GuestCreate):
    db_guest = models.Guest(**guest.dict())
    db.add(db_guest)
    db.commit()
    db.refresh(db_guest)
    
    create_invitation_for_guest(db, db_guest.id)
    db.refresh(db_guest)
    
    return db_guest

def get_guests(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Guest).offset(skip).limit(limit).all()

# CRUD for Invitations
def create_invitation_for_guest(db: Session, guest_id: int):
    qr_value = str(uuid.uuid4())
    # Tạo mã mời dễ đọc, ví dụ: GM0001, GM0002
    human_code = f"GM{guest_id:04d}" 
    
    db_invitation = models.Invitation(
        guest_id=guest_id,
        qr_code=qr_value,
        human_readable_code=human_code # Gán mã mời vào đây
    )
    db.add(db_invitation)
    db.commit()
    db.refresh(db_invitation)
    return db_invitation

def get_invitation_by_qr(db: Session, qr_code: str):
    return db.query(models.Invitation).filter(models.Invitation.qr_code == qr_code).first()

# HÀM NÀY ĐƯỢC KHÔI PHỤC LẠI
def get_invitation_by_code(db: Session, code: str):
    """Tìm kiếm lời mời bằng mã mời dạng text."""
    return db.query(models.Invitation).filter(models.Invitation.human_readable_code == code).first()

def get_all_invitations(db: Session):
    return db.query(models.Invitation).all()