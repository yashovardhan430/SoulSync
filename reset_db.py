import sqlite3

conn = sqlite3.connect("soulsync.db")
cursor = conn.cursor()

cursor.execute("DROP TABLE screenings")

conn.commit()
conn.close()

print("table deleted")