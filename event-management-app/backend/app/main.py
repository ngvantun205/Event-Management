import datetime
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType

# Import các thành phần từ chính ứng dụng của bạn
from . import crud, models, schemas
from .database import engine, get_db
from .config import settings # Import file config mới

# Lệnh này đảm bảo các bảng sẽ được tạo trong database khi ứng dụng khởi động
models.Base.metadata.create_all(bind=engine)

# Khởi tạo ứng dụng FastAPI
app = FastAPI(title="Event Guest Management API")

# Cấu hình CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cấu hình để gửi email, đọc thông tin từ file .env
conf = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

# --- API Endpoints ---

# THAY ĐỔI LỚN TẠI ĐÂY: Chuyển endpoint này thành async và thêm logic gửi mail
@app.post("/guests/", response_model=schemas.Guest)
async def create_guest_and_send_invite(guest: schemas.GuestCreate, db: Session = Depends(get_db)):
    """
    Endpoint để tạo một khách mời mới và tự động gửi email mời.
    """
    # Kiểm tra xem email hoặc SĐT đã tồn tại chưa để tránh trùng lặp
    if crud.get_guest_by_email(db, email=guest.email):
        raise HTTPException(status_code=400, detail="Email đã được đăng ký")
    if crud.get_guest_by_phone(db, phone=guest.phone):
        raise HTTPException(status_code=400, detail="Số điện thoại đã được đăng ký")

    # Tạo khách mời và lời mời trong database
    new_guest = crud.create_guest(db=db, guest=guest)
    invitation = new_guest.invitation

    # Chuẩn bị nội dung email mời
    # Link sẽ trỏ thẳng đến trang rsvp.html của bạn
    html_content = f"""
    <html>
    <body>
        <h2>Trân trọng kính mời Ông/Bà: {new_guest.full_name}</h2>
        <p>Tới tham dự Lễ kỷ niệm 15 năm thành lập Công ty A.</p>
        <p>Sự hiện diện của bạn là niềm vinh hạnh cho chúng tôi.</p>
        <p>Vui lòng xác nhận tham dự bằng cách nhấn vào đường dẫn bên dưới:</p>
        <a href="http://127.0.0.1:5500/frontend/rsvp.html?qr={invitation.qr_code}" 
           style="padding: 10px 15px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px;">
           Xác nhận tham dự
        </a>
        <p>Trân trọng,</p>
        <p>Ban tổ chức.</p>
    </body>
    </html>
    """

    message = MessageSchema(
        subject="Thư mời tham dự Lễ kỷ niệm 15 năm Công ty A",
        recipients=[guest.email],
        body=html_content,
        subtype=MessageType.html
    )

    # Gửi email
    fm = FastMail(conf)
    try:
        await fm.send_message(message)
    except Exception as e:
        print(f"Lỗi gửi email đến {guest.email}: {e}")

    return new_guest

# --- Các endpoint còn lại giữ nguyên như cũ ---
# ... (GET /guests/, GET /invitations/, GET /invitation/{qr_code}, POST /rsvp/{qr_code}, etc.)
# ... (Bạn chỉ cần đảm bảo các endpoint khác vẫn tồn tại trong file này)
@app.get("/guests/", response_model=list[schemas.Guest])
def read_guests(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_guests(db, skip=skip, limit=limit)

@app.get("/invitations/", response_model=list[schemas.Invitation])
def read_invitations(db: Session = Depends(get_db)):
    return crud.get_all_invitations(db)

@app.get("/invitation/{qr_code}", response_model=schemas.Invitation)
def get_invitation_by_qr(qr_code: str, db: Session = Depends(get_db)):
    invitation = crud.get_invitation_by_qr(db, qr_code)
    if not invitation:
        raise HTTPException(status_code=404, detail="Thư mời không hợp lệ")
    return invitation

@app.post("/rsvp/{qr_code}", response_model=schemas.Invitation)
def update_rsvp(qr_code: str, rsvp: schemas.RsvpUpdate, db: Session = Depends(get_db)):
    invitation = crud.get_invitation_by_qr(db, qr_code)
    if not invitation:
        raise HTTPException(status_code=404, detail="Thư mời không hợp lệ")
    invitation.rsvp_status = rsvp.status
    db.commit()
    db.refresh(invitation)
    return invitation

@app.post("/checkin/{qr_code}", response_model=schemas.CheckInStatus)
def check_in_guest(qr_code: str, db: Session = Depends(get_db)):
    invitation = crud.get_invitation_by_qr(db, qr_code=qr_code)
    if not invitation:
        return schemas.CheckInStatus(status="error", message="Mã QR không hợp lệ.")
    if invitation.checkin_time:
        return schemas.CheckInStatus(status="already_checked_in", message=f"Khách mời đã check-in lúc {invitation.checkin_time.strftime('%H:%M:%S')}", guest_info=invitation.guest)
    invitation.checkin_time = datetime.datetime.now()
    db.commit()
    db.refresh(invitation)
    return schemas.CheckInStatus(status="success", message="Check-in thành công!", guest_info=invitation.guest)

@app.get("/reports/summary", response_model=schemas.ReportSummary)
def get_report_summary(db: Session = Depends(get_db)):
    invitations = crud.get_all_invitations(db)
    total_guests = len(invitations)
    pending = sum(1 for inv in invitations if inv.rsvp_status == models.GuestStatus.PENDING)
    accepted = sum(1 for inv in invitations if inv.rsvp_status == models.GuestStatus.ACCEPTED)
    declined = sum(1 for inv in invitations if inv.rsvp_status == models.GuestStatus.DECLINED)
    checked_in = sum(1 for inv in invitations if inv.checkin_time is not None)
    return schemas.ReportSummary(total_guests=total_guests, pending_rsvp=pending, accepted_rsvp=accepted, declined_rsvp=declined, checked_in=checked_in)