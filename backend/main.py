from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from passlib.context import CryptContext
from jose import jwt
from pypdf import PdfReader
import uuid
import os

from fastapi.middleware.cors import CORSMiddleware
from rag import create_index, search

SECRET = "mysecretkey"

app = FastAPI()

# ✅ CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ DB (FIXED)
engine = create_engine(
    "sqlite:///./test.db",
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ✅ Password hashing
pwd_context = CryptContext(schemes=["bcrypt"])

# ================= MODELS ================= #

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    password = Column(String)

class Bot(Base):
    __tablename__ = "bots"
    id = Column(String, primary_key=True)
    user_id = Column(Integer)
    name = Column(String)

Base.metadata.create_all(bind=engine)

# ================= SCHEMAS ================= #

class UserCreate(BaseModel):
    email: str
    password: str

class Login(BaseModel):
    email: str
    password: str

class BotCreate(BaseModel):
    name: str

class ChatRequest(BaseModel):
    message: str

# ================= UTILS ================= #

def hash_password(p):
    return pwd_context.hash(p)

def verify(p, h):
    return pwd_context.verify(p, h)

def create_token(data):
    return jwt.encode(data, SECRET, algorithm="HS256")

def get_user(token: str):
    try:
        data = jwt.decode(token, SECRET, algorithms=["HS256"])
        return data["user_id"]
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

# ================= ROUTES ================= #

# 🔐 SIGNUP
@app.post("/signup")
def signup(user: UserCreate, db: Session = Depends(get_db)):

    print("\n--- SIGNUP DEBUG ---")
    print("Incoming:", user.email, user.password)

    existing = db.query(User).filter(User.email == user.email).first()

    if existing:
        print("❌ User already exists:", existing.email)
        raise HTTPException(status_code=400, detail="User already exists")

    hashed = hash_password(user.password)
    print("Hashed password:", hashed)

    new_user = User(email=user.email, password=hashed)

    db.add(new_user)
    db.commit()

    saved = db.query(User).filter(User.email == user.email).first()
    print("Saved user:", saved.email if saved else None)

    print("✅ SIGNUP SUCCESS\n")

    return {"msg": "User created"}


# 🔐 LOGIN
@app.post("/login")
def login(data: Login, db: Session = Depends(get_db)):

    print("\n--- LOGIN DEBUG ---")
    print("Input:", data.email, data.password)

    user = db.query(User).filter(User.email == data.email).first()

    if not user:
        print("❌ User NOT FOUND")
        raise HTTPException(status_code=400, detail="User not found")

    print("User found:", user.email)
    print("Stored hash:", user.password)

    is_valid = verify(data.password, user.password)
    print("Password match:", is_valid)

    if not is_valid:
        print("❌ WRONG PASSWORD")
        raise HTTPException(status_code=400, detail="Wrong password")

    token = create_token({"user_id": user.id})

    print("✅ LOGIN SUCCESS\n")

    return {"token": token}


# 🤖 CREATE BOT
@app.post("/create-bot")
def create_bot(bot: BotCreate, token: str, db: Session = Depends(get_db)):

    user_id = get_user(token)

    bot_id = str(uuid.uuid4())

    new_bot = Bot(
        id=bot_id,
        user_id=user_id,
        name=bot.name
    )

    db.add(new_bot)
    db.commit()

    return {"bot_id": bot_id}


# 📄 UPLOAD PDF
@app.post("/upload-pdf/{bot_id}")
async def upload_pdf(bot_id: str, file: UploadFile = File(...)):

    os.makedirs("uploads", exist_ok=True)

    file_path = f"uploads/{uuid.uuid4()}_{file.filename}"

    with open(file_path, "wb") as f:
        f.write(await file.read())

    reader = PdfReader(file_path)

    text = ""

    for page in reader.pages:
        content = page.extract_text()
        if content:
            text += content + "\n"

    if not text.strip():
        raise HTTPException(status_code=400, detail="PDF has no readable text")

    # chunking
    words = text.split()
    chunks = []
    chunk_size = 300

    for i in range(0, len(words), chunk_size):
        chunk = " ".join(words[i:i+chunk_size])
        chunks.append(chunk)

    create_index(bot_id, chunks)

    return {"msg": "PDF processed successfully"}


# 💬 CHAT
@app.post("/chat/{bot_id}")
def chat(bot_id: str, req: ChatRequest):

    context_chunks = search(bot_id, req.message)

    cleaned = []
    for c in context_chunks:
        c = c.replace("\n", " ").strip()
        if len(c) > 30:
            cleaned.append(c)

    if not cleaned:
        return {"reply": "I don't know. Please contact support."}

    combined = "\n\n".join(cleaned[:3])

    reply = combined

    if len(reply) > 500:
        reply = reply[:500] + "..."

    return {"reply": reply}