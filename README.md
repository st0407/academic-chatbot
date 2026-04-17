# Academic Chatbot 🎓

A simple chatbot made for answering academic questions using Python, Flask, MySQL, HTML, CSS, and JavaScript.

## 🚀 Features

- Ask academic questions
- Finds best matching answer
- Uses TF-IDF + Cosine Similarity
- Chat history stored in MySQL
- New Chat option
- Delete chats
- Fast responses with cache

## 🛠 Technologies Used

- Python
- Flask
- MySQL
- HTML
- CSS
- JavaScript
- Scikit-learn

## 📁 Files

- app.py → Main backend
- index.html → Frontend UI
- qa_data.csv → Questions & Answers data
- reload_academics_data.py → Reload CSV to DB
- db_test.py → Test database connection

## ▶️ How to Run

Install packages:

```bash id="4qj7ma"
pip install flask flask-cors python-dotenv mysql-connector-python scikit-learn