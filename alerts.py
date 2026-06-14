# alerts.py
import sqlite3
from datetime import datetime


def send_alert(user_code: str, severity: str) -> None:
    """
    Log a crisis alert to the database and print a console warning.
    In production you could extend this to send an SMS / email to a guardian.
    """
    print(
        f"\n[SoulSync ALERT] User {user_code} scored '{severity}' "
        f"at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}. "
        "Please follow up with appropriate crisis support.\n"
    )

    try:
        conn = sqlite3.connect("soulsync.db")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                user_code  TEXT,
                severity   TEXT,
                created_at TEXT DEFAULT (datetime('now','localtime'))
            )
        """)
        conn.execute(
            "INSERT INTO alerts(user_code, severity) VALUES (?, ?)",
            (user_code, severity)
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"[SoulSync] Could not log alert: {e}")
