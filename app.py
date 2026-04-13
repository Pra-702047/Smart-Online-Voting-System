from flask import Flask, render_template, request, redirect, session
import sqlite3
import random

app = Flask(__name__)
app.secret_key = 'secret123'

# 🔹 DB setup
def init_db():
    conn = sqlite3.connect('voting.db')
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT,
        has_voted INTEGER DEFAULT 0
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        votes INTEGER DEFAULT 0
    )''')

    # Default candidates
    c.execute("INSERT OR IGNORE INTO candidates (id,name) VALUES (1,'Candidate A')")
    c.execute("INSERT OR IGNORE INTO candidates (id,name) VALUES (2,'Candidate B')")

    conn.commit()
    conn.close()

init_db()

# 🔹 HOME
@app.route('/')
def home():
    return render_template('home.html')

# 🔹 LOGIN + OTP
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = sqlite3.connect('voting.db')
        c = conn.cursor()

        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username,password))
        user = c.fetchone()
        conn.close()

        if user:
            if user[3] == 1:
                return "❌ You already voted!"

            otp = str(random.randint(1000, 9999))
            session['otp'] = otp
            session['temp_user'] = user[0]

            print("OTP:", otp)

            return render_template('otp.html')
        else:
            return "❌ Invalid login"

    return render_template('login.html')

# 🔹 OTP VERIFY
@app.route('/verify_otp', methods=['POST'])
def verify_otp():
    user_otp = request.form['otp']

    if user_otp == session.get('otp'):
        session['user_id'] = session.get('temp_user')

        session.pop('otp', None)
        session.pop('temp_user', None)

        return redirect('/vote')
    else:
        return "❌ Invalid OTP"

# 🔹 LOGOUT
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# 🔹 VOTE
@app.route('/vote', methods=['GET','POST'])
def vote():
    if 'user_id' not in session:
        return redirect('/login')

    conn = sqlite3.connect('voting.db')
    c = conn.cursor()

    if request.method == 'POST':
        candidate_id = request.form['candidate']

        c.execute("UPDATE candidates SET votes=votes+1 WHERE id=?", (candidate_id,))
        c.execute("UPDATE users SET has_voted=1 WHERE id=?", (session['user_id'],))

        conn.commit()
        conn.close()

        return redirect('/result')

    c.execute("SELECT * FROM candidates")
    candidates = c.fetchall()
    conn.close()

    return render_template('vote.html', candidates=candidates)

# 🔹 RESULT
@app.route('/result')
def result():
    conn = sqlite3.connect('voting.db')
    c = conn.cursor()

    c.execute("SELECT * FROM candidates")
    candidates = c.fetchall()

    winner = max(candidates, key=lambda x: x[2])

    conn.close()

    return render_template('result.html', candidates=candidates, winner=winner)

# 🔹 REGISTER
@app.route('/register', methods=['POST'])
def register():
    username = request.form['username']
    password = request.form['password']

    conn = sqlite3.connect('voting.db')
    c = conn.cursor()

    c.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))

    conn.commit()
    conn.close()

    return redirect('/login')

# 🔹 ADMIN PANEL
@app.route('/admin')
def admin_panel():
    if 'user_id' not in session:
        return redirect('/login')

    conn = sqlite3.connect('voting.db')
    c = conn.cursor()

    c.execute("SELECT * FROM candidates")
    candidates = c.fetchall()

    conn.close()
    return render_template('admin.html', candidates=candidates)

# 🔹 ADD CANDIDATE
@app.route('/add_candidate', methods=['POST'])
def add_candidate():
    name = request.form['name']

    conn = sqlite3.connect('voting.db')
    c = conn.cursor()

    c.execute("INSERT INTO candidates (name, votes) VALUES (?, 0)", (name,))

    conn.commit()
    conn.close()

    return redirect('/admin')

# 🔹 RESET VOTES
@app.route('/reset_votes', methods=['POST'])
def reset_votes():
    conn = sqlite3.connect('voting.db')
    c = conn.cursor()

    c.execute("UPDATE candidates SET votes = 0")
    c.execute("UPDATE users SET has_voted = 0")

    conn.commit()
    conn.close()

    return redirect('/admin')

if __name__ == '__main__':
    app.run(debug=True)