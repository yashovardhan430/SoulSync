# database.py

import sqlite3

conn = sqlite3.connect("soulsync.db")
cursor = conn.cursor()

# USERS TABLE

cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_code TEXT UNIQUE,
    password TEXT
)
""")

# SCREENINGS TABLE

cursor.execute("""
CREATE TABLE IF NOT EXISTS screenings(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_code TEXT,
    phq_score INTEGER,
    gad_score INTEGER,
    severity TEXT,
    ai_analysis TEXT,
    recommendation TEXT
)
""")

conn.commit()
conn.close()

print("Database Ready")