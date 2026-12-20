
import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "personal.db"

app = FastAPI(title="My Personal AI Chatbot")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


# ---------------- DATABASE ----------------

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS personal_info (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                information TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS chat_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


@app.on_event("startup")
def startup():
    create_tables()


# ---------------- REQUEST MODELS ----------------

class QuestionRequest(BaseModel):
    question: str


class InfoRequest(BaseModel):
    category: str
    information: str


# ---------------- HOME ----------------

@app.get("/")
def home():
    return {"message": "Personal AI Chatbot is running!"}


# ---------------- PERSONAL INFORMATION ----------------

@app.get("/personal-info")
def get_personal_info():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM personal_info ORDER BY id"
        ).fetchall()

    return {
        "information": [
            dict(row) for row in rows
        ]
    }


@app.post("/add-info")
def add_info(data: InfoRequest):
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO personal_info (category, information)
            VALUES (?, ?)
            """,
            (data.category, data.information)
        )

    return {
        "message": "Information added successfully!",
        "id": cursor.lastrowid
    }


# ---------------- CHAT HISTORY ----------------

@app.get("/chat-history")
def get_chat_history():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM chat_history ORDER BY id"
        ).fetchall()

    return {
        "history": [dict(row) for row in rows]
    }


# DELETE ALL CHAT MESSAGES
@app.delete("/delete-chat")
def delete_chat():
    with get_connection() as conn:
        conn.execute("DELETE FROM chat_history")

    return {
        "message": "All chat messages deleted successfully!"
    }


# ---------------- RAG SEARCH ----------------

def get_pdf_context(question):
    try:
        from pdf_processor import search_faiss

        results = search_faiss(question, top_k=3)

        context = ""

        for result in results:
            context += result["chunk"] + "\n\n"

        return context

    except Exception as error:
        print("PDF search error:", error)
        return ""


# ---------------- CHAT ----------------

@app.post("/chat")
def chat(data: QuestionRequest):

    question = data.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    # Get personal information from SQLite
    with get_connection() as conn:
        info_rows = conn.execute(
            "SELECT category, information FROM personal_info"
        ).fetchall()

        history_rows = conn.execute(
            """
            SELECT role, message FROM chat_history
            ORDER BY id DESC LIMIT 10
            """
        ).fetchall()

    personal_context = "\n".join(
        f"{row['category']}: {row['information']}"
        for row in info_rows
    )

    pdf_context = get_pdf_context(question)

    history = list(reversed(history_rows))

    messages = [
        {
            "role": "system",
            "content": f"""
You are a personal AI assistant.

Answer questions using the provided personal information
and PDF context.

If the answer is not available, say you do not have
enough information. Never invent personal facts.

PERSONAL INFORMATION:
{personal_context}

PDF CONTEXT:
{pdf_context}
"""
        }
    ]

    for item in history:
        if item["role"] in ("user", "assistant"):
            messages.append({
                "role": item["role"],
                "content": item["message"]
            })

    messages.append({
        "role": "user",
        "content": question
    })

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            temperature=0.3
        )

        answer = response.choices[0].message.content

        # Save both messages
        with get_connection() as conn:
            conn.executemany(
                """
                INSERT INTO chat_history (role, message)
                VALUES (?, ?)
                """,
                [
                    ("user", question),
                    ("assistant", answer)
                ]
            )

        return {
            "question": question,
            "answer": answer,
            "pdf_context_used": bool(pdf_context)
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

