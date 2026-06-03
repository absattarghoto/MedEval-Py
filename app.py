from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import sqlite3
from rapidfuzz import fuzz
import ollama

# ---------------- APP SETUP ----------------
app = Flask(__name__)
CORS(app)

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect("chatbot.db")
    c = conn.cursor()

    # Create table
    c.execute("""
        CREATE TABLE IF NOT EXISTS qa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT UNIQUE,
            answer TEXT
        )
    """)

    # Sample medical data
    sample_data = [
        ("fever", "Drink plenty of water, take rest, and use paracetamol if needed."),
        ("headache", "Rest, drink water, and avoid stress."),
        ("cough", "Drink warm water and avoid cold drinks."),

        ("mojhy fever hai kya kro",
         "Take Panadol tablet, rest, and drink plenty of water.\nIf fever continues more than 2 days, consult a doctor."),

        ("i have fever what can i do",
         "Take Panadol tablet, rest, and drink plenty of water.\nIf fever continues more than 2 days, consult a doctor."),

        ("fever kya karun",
         "Take Panadol tablet, rest, and drink plenty of water.\nIf fever continues more than 2 days, consult a doctor."),

        ("bukhar ho gaya kya karun",
         "Take Panadol tablet, rest, and drink plenty of water.\nIf fever continues more than 2 days, consult a doctor."),

        ("motion ho rahi hai kya kro",
         "Drink ORS solution, take light food, and drink plenty of water.\nIf motion continues more than 2 days, consult a doctor."),

        ("i have diarrhea what should i do",
         "Drink ORS, avoid oily food, and stay hydrated.\nIf it continues, see a doctor."),

        ("loose motion ho rahi hai",
         "Take ORS, eat bananas, and avoid spicy food.\nIf severe, consult a doctor."),

        ("stomach loose motion kya kro",
         "Drink ORS solution and rest.\nIf it continues more than 2 days, see a doctor."),

        ("i am passing watery stool what to do",
         "Drink ORS, stay hydrated, and eat light food.\nIf it continues, consult a doctor."),

        ("pet kharab hai aur motion ho rahi hai",
         "Avoid heavy food, drink ORS, and rest.\nIf symptoms continue, see a doctor."),

        ("frequent motion ho rahi hai kya kro",
         "Drink ORS, avoid milk and spicy food.\nIf frequent motion continues, consult a doctor."),

        ("i have stomach upset and diarrhea",
         "Take ORS, eat simple food, and rest.\nIf it persists, see a doctor."),

        ("motion ruk nahi rahi kya kro",
         "Drink ORS immediately and avoid solid food for some time.\nIf it continues more than 24–48 hours, consult a doctor."),

        ("hi", "Hi 👋 How can I help you?")
    ]

    # Insert data safely
    for q, a in sample_data:
        c.execute(
            "INSERT OR IGNORE INTO qa (question, answer) VALUES (?, ?)",
            (q, a)
        )

    conn.commit()
    conn.close()

# Initialize DB
init_db()

# ---------------- HOME PAGE ----------------
@app.route("/")
def home():
    return render_template("index.html")

# ---------------- ADD Q/A ----------------
@app.route("/add", methods=["POST"])
def add_data():
    try:
        data = request.json

        question = data["question"].lower()
        answer = data["answer"]

        conn = sqlite3.connect("chatbot.db")
        c = conn.cursor()

        c.execute(
            "INSERT OR REPLACE INTO qa (question, answer) VALUES (?, ?)",
            (question, answer)
        )

        conn.commit()
        conn.close()

        return jsonify({
            "status": "success",
            "msg": "Saved successfully"
        })

    except Exception as e:
        return jsonify({
            "status": "error",
            "msg": str(e)
        })

# ---------------- FIND BEST MATCH ----------------
def find_best_match(user_msg):
    conn = sqlite3.connect("chatbot.db")
    c = conn.cursor()

    c.execute("SELECT question, answer FROM qa")
    rows = c.fetchall()

    conn.close()

    best_score = 0
    best_answer = None

    for question, answer in rows:
        score = fuzz.ratio(user_msg, question)

        if score > best_score:
            best_score = score
            best_answer = answer

    # If similarity > 70 return DB answer
    if best_score >= 70:
        return best_answer

    return None

# ---------------- CHAT API ----------------
@app.route("/chat", methods=["POST"])
def chat():
    try:
        data = request.json
        user_msg = data["message"].lower()

        # 1️⃣ CHECK DATABASE USING FUZZY MATCH
        db_reply = find_best_match(user_msg)

        if db_reply:
            return jsonify({
                "reply": db_reply
            })

        # 2️⃣ USE LOCAL AI (OLLAMA)
        response = ollama.chat(
            model='mistral',
            messages=[
                {
                    'role': 'system',
                    'content': (
                        'You are a medical assistant. '
                        'Give short and simple medical advice. '
                        'Always suggest consulting a doctor if symptoms are serious.'
                    )
                },
                {
                    'role': 'user',
                    'content': user_msg
                }
            ]
        )

        ai_reply = response['message']['content']

        return jsonify({
            "reply": ai_reply
        })

    except Exception as e:
        return jsonify({
            "reply": f"Error: {str(e)}"
        })

# ---------------- RUN SERVER ----------------
if __name__ == "__main__":
    app.run(debug=True)