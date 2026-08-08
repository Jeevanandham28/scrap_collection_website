from flask import Flask, render_template, request, redirect, url_for, flash, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'secret123'  
DATABASE = "scrap_collection.db"

USER_CREDENTIALS = {'username': 'admin', 'password': 'password'}

def init_db():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pickups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                address TEXT NOT NULL,
                contact TEXT NOT NULL,
                scrap_type TEXT NOT NULL,
                pickup_date DATE NOT NULL,
                pickup_time TIME NOT NULL
            )
        """)
        conn.commit()


@app.route("/")
def home():
    return render_template("entrence.html")

#admin development
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if username == USER_CREDENTIALS['username'] and password == USER_CREDENTIALS['password']:
            session['user'] = username
            flash('Login successful!', 'success')
            return redirect(url_for('adminhome'))
        else:
            flash('Invalid Username or Password. Try again.', 'danger')
    
    return render_template('adminlog.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('home'))

@app.route("/adminlog")
def admin():
    return render_template("adminlog.html")

@app.route("/adminhome")
def adminhome():
    if not session.get('user'):
        return redirect(url_for('login'))
    return render_template("adminhome.html")

@app.route("/adminview_request", methods=["GET", "POST"])
def adminview_request():
    if not session.get('user'):
        return redirect(url_for('login'))
    if request.method == "POST":
            request_id = request.form.get("request_id")
            if request_id:
                with sqlite3.connect(DATABASE) as conn:
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM pickups WHERE id = ?", (request_id,))
                    conn.commit()
            return redirect(url_for("adminview_request"))

    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pickups")
        data = cursor.fetchall()  
    return render_template("adminview_request.html", requests=data)





#user development
@app.route("/user")
def user():
    return render_template("home.html")

@app.route("/schedule/", methods=["GET", "POST"])
def schedule():
    if request.method == "POST":
        name = request.form["name"]
        address = request.form["address"]
        contact = request.form["contact"]
        scrap_type = request.form["scrap_type"]
        pickup_date = request.form["pickup_date"]
        pickup_time = request.form["pickup_time"]

        selected_date = datetime.strptime(pickup_date, "%Y-%m-%d")
        selected_time = datetime.strptime(pickup_time, "%H:%M").time()
        today = datetime.today()

        if selected_date < today:
            flash("Invalid date. Please choose a future date.", "error")
            return redirect(url_for("schedule"))

        if selected_date.weekday() in [5, 6]: 
            flash("Pickups are not available on weekends. Please choose a weekday.", "error")
            return redirect(url_for("schedule"))

        working_start = datetime.strptime("09:00", "%H:%M").time()
        working_end = datetime.strptime("18:00", "%H:%M").time()
        if selected_time < working_start or selected_time > working_end:
            flash("Pickups can only be scheduled between 9 AM and 6 PM. Please choose a valid time.", "error")
            return redirect(url_for("schedule"))

        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM pickups WHERE pickup_date = ? AND pickup_time = ?
            """, (pickup_date, pickup_time))
            existing_booking = cursor.fetchone()
            if existing_booking:
                flash("The selected time on this date is already booked. Please choose a different time.", "error")
                return redirect(url_for("schedule"))

        with sqlite3.connect(DATABASE) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO pickups (name, address, contact, scrap_type, pickup_date, pickup_time)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, address, contact, scrap_type, pickup_date, pickup_time))
            conn.commit()

        flash("Pickup scheduled successfully!", "success")
        return redirect(url_for("schedule"))

    return render_template("schedule.html")


@app.route("/view-requests")
def view_requests():
    with sqlite3.connect(DATABASE) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id,name,pickup_date,pickup_time FROM pickups")
        data = cursor.fetchall()  
    return render_template("view_requests.html", requests=data)

@app.route("/contact")
def contact():
    return render_template("contact.html")

@app.after_request
def add_no_cache_headers(response):
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
