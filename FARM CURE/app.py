from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
import requests
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

app = Flask(__name__)
app.secret_key = "farmcure_super_secret_key"

def init_db():
    try:
        conn = mysql.connector.connect(host="localhost", user="root", password="")
        cursor = conn.cursor()
        cursor.execute("CREATE DATABASE IF NOT EXISTS Farm_cure")
        conn.close()

        conn = mysql.connector.connect(host="localhost", user="root", password="", database="Farm_cure")
        cursor = conn.cursor()
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL
        )
        """)
        conn.close()
    except Exception as e:
        print("Warning: Database initialization failed. Ensure XAMPP is running. Error:", e)

init_db()

def get_db():
    return mysql.connector.connect(host="localhost", user="root", password="", database="Farm_cure")

OLLAMA_URL = "http://localhost:11434/api/generate"

def get_ai_response(user_input):
    prompt = f"""
You are FARM CURE AI.

Help farmers with:
- crop diseases
- pest control
- precautions

Give:
1. Cause
2. Solution
3. Prevention

Farmer question: {user_input}
"""
    try:
        response = requests.post(OLLAMA_URL, json={
            "model": "tinyllama",
            "prompt": prompt,
            "stream": False
        })
        return response.json()["response"]
    except Exception as e:
        return "Network Error. Please make sure Ollama is running correctly locally!"

@app.route("/")
def home():
    if "username" not in session:
        return redirect(url_for("login"))
    return render_template("index.html", username=session["username"])

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        
        if not username or not password:
            flash("Username and password are required.")
            return redirect(url_for("register"))

        try:
            db = get_db()
            cursor = db.cursor()
            
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                flash("Username already exists!")
                return redirect(url_for("register"))
                
            hashed_pw = generate_password_hash(password)
            cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, hashed_pw))
            db.commit()
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))
        except Exception as e:
            flash("A database error occurred. Ensure XAMPP is running!")
            print(e)
        finally:
            if 'db' in locals() and db.is_connected():
                cursor.close()
                db.close()
                
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        try:
            db = get_db()
            cursor = db.cursor(dictionary=True)
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user = cursor.fetchone()
            
            if user and check_password_hash(user["password_hash"], password):
                session["username"] = user["username"]
                return redirect(url_for("home"))
            else:
                flash("Invalid username or password.")
        except Exception as e:
            flash("Database error connecting to XAMPP.")
            print(e)
        finally:
            if 'db' in locals() and db.is_connected():
                cursor.close()
                db.close()
                
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("login"))

@app.route("/chat", methods=["POST"])
def chat():
    if "username" not in session:
        return jsonify({"reply": "Unauthorized."}), 401
    
    user_message = request.json.get("message", "")
    if not user_message:
        return jsonify({"reply": "Empty message."}), 400
        
    ai_reply = get_ai_response(user_message)
    return jsonify({"reply": ai_reply})

if __name__ == "__main__":
    app.run(debug=True)