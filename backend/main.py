# main.py
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, HttpUrl, EmailStr
import sqlite3
from pathlib import Path
import shutil
import traceback
import uuid
from bs4 import BeautifulSoup

# Password hashing
from passlib.hash import argon2

# --- Video utilities ---
from utils.summarizer import (
    generate_structured_notes,
    generate_quiz_from_transcript,
    generate_flashcards_from_transcript,
    answer_question_about_transcript,
)
from utils.transcriber import transcribe_audio
from utils.video_downloader import download_video
from utils.frame_extractor import extract_key_frames

# --- FastAPI instance ---
app = FastAPI(title="VidNote AI")

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Static downloads folder ---
DOWNLOADS_DIR = Path("downloads")
app.mount("/downloads", StaticFiles(directory=DOWNLOADS_DIR), name="downloads")

# --- Database ---
DB_FILE = Path("vidnote_ai.db")

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    """Create database and users table if it does not exist."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()

# Call database initializer on startup
initialize_database()

# --- Models ---
class VideoURL(BaseModel):
    url: HttpUrl

class User(BaseModel):
    email: EmailStr
    password: str

# --- Auth endpoints ---
@app.post("/signup")
def signup(user: User):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM users WHERE email=?", (user.email,))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Email already registered")

        password_hash = argon2.hash(user.password)
        cursor.execute(
            "INSERT INTO users (email, password_hash) VALUES (?, ?)",
            (user.email, password_hash)
        )
        conn.commit()
        return {"message": "Signup successful"}
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

@app.post("/login")
def login(user: User):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT password_hash FROM users WHERE email=?", (user.email,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=401, detail="Invalid email or password")

        stored_hash = row["password_hash"]
        if not argon2.verify(user.password, stored_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password")

        return {"message": "Login successful"}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cursor.close()
        conn.close()

# --- Video endpoints ---
@app.post("/generate-summary/")
async def generate_summary(data: VideoURL):
    try:
        video_id = str(uuid.uuid4())
        
        # --- DEBUG: Check transcript ---
        transcript = transcribe_audio(str(data.url))
        print(f"[DEBUG] Transcript length: {len(transcript.split())} words")
        print(f"[DEBUG] Transcript preview: {transcript[:300]}...")  # first 300 chars

        if not transcript:
            raise RuntimeError("Transcript could not be generated")

        notes_html = generate_structured_notes(transcript)
        return {"message": "Structured notes generated", "notes": notes_html, "video_id": video_id}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate-quiz/")
async def generate_quiz(data: VideoURL):
    try:
        transcript = transcribe_audio(str(data.url))
        if not transcript:
            raise RuntimeError("Transcript is empty")

        summary_html = generate_structured_notes(transcript)
        summary_text = BeautifulSoup(summary_html, "html.parser").get_text(separator=" ")
        questions = generate_quiz_from_transcript(summary_text)
        return {"questions": questions}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/key-frames/")
async def key_frame_generation(data: VideoURL):
    try:
        video_path = download_video(str(data.url))
        key_frame_paths = extract_key_frames(video_path)
        frame_urls = [f"/downloads/{Path(path).name}" for path in key_frame_paths]
        return {"message": "Key frames generated successfully", "frames": frame_urls}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Key frame generation failed: {str(e)}")

@app.post("/generate-flashcards/")
async def flashcards_endpoint(request: Request):
    try:
        data = await request.json()
        url = data.get("youtube_url")
        if not url:
            raise HTTPException(status_code=400, detail="youtube_url is required")

        transcript = transcribe_audio(url)
        if not transcript:
            raise HTTPException(status_code=500, detail="Transcript could not be extracted")

        flashcards = generate_flashcards_from_transcript(transcript)
        return {"flashcards": flashcards}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Flashcard generation failed: {str(e)}")

@app.post("/ask-question/")
async def chatbot_handler(request: Request):
    try:
        data = await request.json()
        question = data.get("question")
        url = data.get("youtube_url")
        if not question or not url:
            raise HTTPException(status_code=400, detail="Missing question or youtube_url")

        transcript = transcribe_audio(url)
        if not transcript:
            raise HTTPException(status_code=500, detail="Transcript could not be extracted")

        response = answer_question_about_transcript(transcript, question)
        return {"answer": response}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Chatbot failed: {str(e)}")

@app.post("/cleanup/{video_id}")
def cleanup_all_downloads(video_id: str):
    try:
        if DOWNLOADS_DIR.exists() and DOWNLOADS_DIR.is_dir():
            for file in DOWNLOADS_DIR.iterdir():
                if file.is_file():
                    file.unlink()
                elif file.is_dir():
                    shutil.rmtree(file)
            return {"message": "All files in 'downloads/' deleted successfully"}
        else:
            return {"message": "'downloads/' folder does not exist"}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Cleanup failed: {str(e)}")
