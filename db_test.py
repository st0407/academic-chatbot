from dotenv import load_dotenv
import os
import mysql.connector
from mysql.connector import Error

# Load credentials from .env file
load_dotenv()

try:
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

    if conn.is_connected():
        print("Connected to MySQL successfully!")
        cursor = conn.cursor()
        cursor.execute("SELECT id, question, answer FROM academics;")
        rows = cursor.fetchall()
        for row in rows:
            print(f"ID: {row[0]} | Q: {row[1]} | A: {row[2]}")
        cursor.close()
        conn.close()
except Error as e:
    print("Error while connecting to MySQL:", e)
