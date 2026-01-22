from fastapi import FastAPI, Request, Form
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from passlib.context import CryptContext
from app.db.database import init_db, create_user, get_user
import re
import os

app = FastAPI()

# Templates location
templates = Jinja2Templates(directory="app/templates")

# Password hashing
pwd_context = CryptContext(
    schemes=["pbkdf2_sha256"],
    deprecated="auto"
)

# Initialize DB on startup
@app.on_event("startup")
def startup():
    init_db()

# ---------- Password helpers ----------

def hash_password(password: str):
    return pwd_context.hash(password)

def verify_password(password: str, hashed: str):
    return pwd_context.verify(password, hashed)

def valid_password(password: str):
    if len(password) < 8:
        return "Password must be at least 8 characters"
    if not re.search(r"[A-Z]", password):
        return "Password must contain at least 1 uppercase letter"
    if not re.search(r"[a-z]", password):
        return "Password must contain at least 1 lowercase letter"
    if not re.search(r"[0-9]", password):
        return "Password must contain at least 1 number"
    return None

# ---------- Routes ----------

@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/signup", response_class=HTMLResponse)
def signup_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})

@app.post("/signup", response_class=HTMLResponse)
def signup(request: Request, username: str = Form(...), password: str = Form(...)):
    error = valid_password(password)
    if error:
        return templates.TemplateResponse(
            "signup.html",
            {"request": request, "error": error}
        )

    try:
        create_user(username, hash_password(password))
    except:
        return templates.TemplateResponse(
            "signup.html",
            {"request": request, "error": "Username already exists"}
        )

    return RedirectResponse("/", status_code=302)

@app.post("/login", response_class=HTMLResponse)
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    user = get_user(username)

    if not user or not verify_password(password, user[1]):
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Invalid credentials"}
        )

    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "username": username}
    )

# ---------- Render entry point ----------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 8000))
    )