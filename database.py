
import sqlite3
from pathlib import Path

# Database location
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "personal.db"


def create_database():

    # Connect to SQLite database
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()

    # Create personal information table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS personal_info (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            information TEXT NOT NULL
        )
    """)

    # Create chat history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            message TEXT NOT NULL
        )
    """)

    # Initial personal information
    personal_data = [
        ("Skill", "Python"),
        ("Interest", "Chess"),
        ("Project", "Personal AI Chatbot"),
        ("Learning", "Generative AI and RAG"),
        ("Achievement", "Reached 1500 Chess Elo")
    ]

    # Insert initial information without duplicates
    for category, information in personal_data:

        cursor.execute("""
            SELECT id FROM personal_info
            WHERE category = ? AND information = ?
        """, (category, information))

        if cursor.fetchone() is None:

            cursor.execute("""
                INSERT INTO personal_info (category, information)
                VALUES (?, ?)
            """, (category, information))

    # Save changes
    connection.commit()

    # Display database information
    cursor.execute("""
        SELECT * FROM personal_info
    """)

    print("\n===== MY PERSONAL DATABASE =====")

    for row in cursor.fetchall():
        print(row)

    print("\nChat history table created!")
    print("Database setup completed successfully!")

    connection.close()


if __name__ == "__main__":
    create_database()

