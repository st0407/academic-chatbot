import csv
import mysql.connector
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Connect to MySQL
conn = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    database=os.getenv("DB_NAME"),
    charset="utf8mb4"
)
cursor = conn.cursor()

#  Clear old truncated data
cursor.execute("DELETE FROM academics")

#  Load CSV safely
with open("qa_data.csv", "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    count = 0
    for row in reader:
        question = row["question"].strip()
        answer = row["answer"].strip()
        cursor.execute(
            "INSERT INTO academics (question, answer) VALUES (%s, %s)",
            (question, answer)
        )
        count += 1

conn.commit()
cursor.close()
conn.close()

print(f"Successfully reloaded {count} records into academics table.")
