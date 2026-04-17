from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import os
import mysql.connector
import uuid
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Load environment variables
load_dotenv()

app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)

# Simple in-memory cache
cache = {}
questions = []
answers = []
vectorizer = None
X = None  # TF-IDF matrix

# --- DB Connection ---
def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        charset="utf8mb4",
        use_pure=True
    )

# --- Load data for ML model ---
def load_data_for_ml():
    global questions, answers, vectorizer, X
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT question, answer FROM academics")
    data = cursor.fetchall()
    cursor.close()
    conn.close()

    questions = [row[0] for row in data]
    answers = [row[1] for row in data]

    if questions:
        vectorizer = TfidfVectorizer()
        X = vectorizer.fit_transform(questions)
        print(f"[ML] Loaded {len(questions)} Q&A pairs for similarity matching.")

# Load ML data at startup
load_data_for_ml()

@app.route("/")
def home():
    return send_from_directory(".", "index.html")

# --- Ask route with ML similarity search ---
@app.route("/ask", methods=["POST"])
def ask_question():
    data = request.get_json() or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"error": "Empty question"}), 400

    session_id = data.get("session_id") or str(uuid.uuid4())
    qkey = question.lower()
    answer = None

    #  Cache check
    if qkey in cache:
        answer = cache[qkey]
    else:
        #  ML TF-IDF + cosine similarity
        if vectorizer is not None and X is not None:
            query_vec = vectorizer.transform([question])
            similarity = cosine_similarity(query_vec, X)
            best_index = similarity.argmax()
            best_score = similarity[0, best_index]

            if best_score > 0.2:  # Confidence threshold
                answer = answers[best_index]

        # Fallback to database search if ML fails
        if not answer:
            conn = get_db_connection()
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT answer FROM academics WHERE LOWER(question) LIKE %s LIMIT 1",
                    (f"%{question.lower()}%",)
                )
                row = cursor.fetchone()
                if row:
                    answer = str(row["answer"])
            finally:
                cursor.close()
                conn.close()

        #  Final fallback
        if not answer:
            answer = f"Sorry, I don't know the exact answer to '{question}' yet."

        cache[qkey] = answer

    # --- Save chat history ---
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id FROM chat_history WHERE session_id = %s AND question = %s LIMIT 1",
            (session_id, "New Chat")
        )
        placeholder = cursor.fetchone()

        if placeholder:
            cursor.execute(
                "UPDATE chat_history SET question=%s, answer=%s WHERE id=%s",
                (question, str(answer), placeholder["id"])
            )
        else:
            cursor.execute(
                "INSERT INTO chat_history (session_id, question, answer) VALUES (%s, %s, %s)",
                (session_id, question, str(answer))
            )
        conn.commit()
    except Exception as e:
        print("Error saving history:", e)
    finally:
        try:
            cursor.close()
            conn.close()
        except Exception:
            pass

    return jsonify({"answer": str(answer), "session_id": session_id})

# --- Create new chat session ---
@app.route("/new_session", methods=["POST"])
def new_session():
    session_id = str(uuid.uuid4())
    try:
        conn = get_db_connection()
        cursor = conn.cursor(buffered=True)
        cursor.execute(
            "INSERT INTO chat_history (session_id, question, answer) VALUES (%s, %s, %s)",
            (session_id, "New Chat", "")
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()
    return jsonify({"session_id": session_id})

# --- Get chat history ---
@app.route("/history/<session_id>", methods=["GET"])
def get_history(session_id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT question, answer, asked_at FROM chat_history WHERE session_id=%s ORDER BY asked_at ASC",
        (session_id,)
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify({"session_id": session_id, "messages": rows})

# --- List chat sessions ---
@app.route("/sessions", methods=["GET"])
def list_sessions():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT t.session_id, t.question AS title, t.asked_at AS started_at
        FROM (
          SELECT session_id, MIN(asked_at) AS first_time
          FROM chat_history
          GROUP BY session_id
        ) AS m
        JOIN chat_history t
          ON t.session_id = m.session_id AND t.asked_at = m.first_time
        ORDER BY m.first_time DESC
        LIMIT 200;
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify({"sessions": rows})

# --- Delete one chat ---
@app.route("/history/<session_id>", methods=["DELETE"])
def delete_history(session_id):
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("DELETE FROM chat_history WHERE session_id=%s", (session_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": f"Chat history for session {session_id} deleted."})

# --- Delete all chats ---
@app.route("/history", methods=["DELETE"])
def delete_all_history():
    conn = get_db_connection()
    cursor = conn.cursor(buffered=True)
    cursor.execute("DELETE FROM chat_history")
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "All chat history deleted."})

if __name__ == "__main__":
    app.run(debug=True)