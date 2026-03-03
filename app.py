
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file
from flask_mysqldb import MySQL
from flask_cors import CORS
import os
import pandas as pd
import io

app = Flask(__name__)
# secret key for sessions
app.secret_key = os.environ.get('SECRET_KEY', 'supersecretkey')
# Make sessions permanent (survive browser close, but respect timeout)
app.permanent_session_lifetime = 24*60*60  # 24 hours

CORS(app)

# -----------------------------
# MySQL Configuration
# -----------------------------
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Nous@12345'
app.config['MYSQL_DB'] = 'car_rentals'

mysql = MySQL(app)

# -----------------------------
# File Upload Folder
# -----------------------------
UPLOAD_FOLDER = 'static/uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

# -----------------------------
# LOGIN ROUTE
# -----------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        user = cur.fetchone()
        cur.close()

        if user:
            session['user'] = username
            return redirect(url_for('home'))
        else:
            return render_template("login.html", error="Invalid Credentials")
    return render_template("login.html")

# -----------------------------
# REGISTER ROUTE
# -----------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        # Validate username and email not empty
        if not username or not email:
            return render_template("login.html", signup_error="Username and email are required")

        # Validate passwords match
        if password != confirm_password:
            return render_template("login.html", signup_error="Passwords do not match")

        if len(password) < 3:
            return render_template("login.html", signup_error="Password must be at least 3 characters")

        # Check if username already exists
        cur = mysql.connection.cursor()
        cur.execute("SELECT username FROM users WHERE username=%s", (username,))
        existing_user = cur.fetchone()

        if existing_user:
            cur.close()
            return render_template("login.html", signup_error="Username already exists. Please choose another.")

        # Create new user
        try:
            cur.execute(
                "INSERT INTO users(username, email, password) VALUES(%s,%s,%s)",
                (username, email, password)
            )
            mysql.connection.commit()
            user_created = cur.fetchone()  # Verify insertion
            cur.close()
            
            # Redirect to login page after successful registration
            return render_template("login.html", signup_success="Account created successfully! Please log in.")
        except Exception as e:
            cur.close()
            return render_template("login.html", signup_error=f"Error creating account: {str(e)}")
    return render_template("login.html")

# -----------------------------
# FORGOT PASSWORD
# -----------------------------
@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == "POST":
        username = request.form['username']
        new_password = request.form['new_password']

        cur = mysql.connection.cursor()
        cur.execute("UPDATE users SET password=%s WHERE username=%s", (new_password, username))
        mysql.connection.commit()
        cur.close()

        return redirect(url_for('password_success'))
    return render_template("forgot_password.html")

# -----------------------------
# PASSWORD SUCCESS PAGE
# -----------------------------
@app.route('/password_success')
def password_success():
    return render_template("password_success.html")

# -----------------------------
# LOGOUT
# -----------------------------
@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect('/login')

# -----------------------------
# HOME PAGE
# -----------------------------
@app.route('/')
def home():
    if 'user' in session:
        return render_template("index.html", user=session['user'])
    else:
        return redirect('/login')

# -----------------------------
# ADD CAR
# -----------------------------
@app.route('/add_car', methods=['POST'])
def add_car():
    model = request.form['model']
    car_number = request.form['car_number']
    status = request.form['status']
    price_per_day = request.form['price_per_day']
    image = request.files['image']

    filename = image.filename
    image.save(os.path.join(UPLOAD_FOLDER, filename))

    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO cars(model, car_number, status, image, price_per_day) VALUES(%s,%s,%s,%s,%s)",
        (model, car_number, status, filename, price_per_day)
    )
    mysql.connection.commit()
    cur.close()
    return "Car Added Successfully"

# -----------------------------
# GET ALL CARS
# -----------------------------
@app.route('/cars', methods=['GET'])
def get_cars():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM cars")
    rows = cur.fetchall()
    cur.close()
    return jsonify(rows)

# -----------------------------
# UPDATE CAR STATUS
# -----------------------------
@app.route('/update_car/<int:id>', methods=['POST'])
def update_car(id):
    status = request.form['status']
    cur = mysql.connection.cursor()
    cur.execute("UPDATE cars SET status=%s WHERE id=%s", (status, id))
    mysql.connection.commit()
    cur.close()
    return "Car Updated Successfully"

# -----------------------------
# DELETE CAR
# -----------------------------
@app.route('/delete_car/<int:id>', methods=['GET'])
def delete_car(id):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM cars WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()

    # Reset AUTO_INCREMENT if no cars
    cur = mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) FROM cars")
    count = cur.fetchone()[0]
    if count == 0:
        cur.execute("ALTER TABLE cars AUTO_INCREMENT = 1")
    cur.close()
    return "Car Deleted Successfully"

# -----------------------------
# BOOK CAR (START BOOKING FLOW)
# -----------------------------
@app.route('/book_car/<int:car_id>', methods=['POST'])
def book_car(car_id):
    if 'user' not in session:
        return redirect('/login')

    username = session['user']
    customer_name = request.form.get('customer_name', '').strip()
    customer_email = request.form.get('customer_email', '').strip()

    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO bookings(username, car_id, status, payment_status, customer_name, customer_email) VALUES(%s,%s,%s,%s,%s,%s)",
        (username, car_id, 'Pending', 'Unpaid', customer_name, customer_email)
    )
    mysql.connection.commit()

    booking_id = cur.lastrowid
    cur.close()

    return redirect(url_for('payment_page', booking_id=booking_id))

# -----------------------------
# PAYMENT PAGE (SIMULATION)
# -----------------------------
@app.route('/payment/<int:booking_id>')
def payment_page(booking_id):
    cur = mysql.connection.cursor()
    # Get car price from booking
    cur.execute(
        "SELECT cars.price_per_day, bookings.rental_days FROM bookings JOIN cars ON bookings.car_id = cars.id WHERE bookings.id=%s",
        (booking_id,)
    )
    result = cur.fetchone()
    cur.close()
    
    # Default price and days if not found
    price = result[0] if result else 100
    days = result[1] if result and result[1] else 7
    total_amount = price * days
    
    return render_template("payment.html", booking_id=booking_id, price_per_day=price, rental_days=days, total_amount=total_amount)

# -----------------------------
# Update rental days in booking
@app.route('/update_rental_days/<int:booking_id>', methods=['POST'])
def update_rental_days(booking_id):
    if 'user' not in session:
        return redirect('/login')
    
    days = request.form.get('days', 7, type=int)
    
    # Validate days
    if days < 1 or days > 365:
        days = 7
    
    cur = mysql.connection.cursor()
    cur.execute("UPDATE bookings SET rental_days=%s WHERE id=%s", (days, booking_id))
    mysql.connection.commit()
    cur.close()
    
    return redirect(url_for('payment_page', booking_id=booking_id))


# -----------------------------
@app.route('/confirm_payment/<int:booking_id>', methods=['POST'])
def confirm_payment(booking_id):
    cur = mysql.connection.cursor()

    # Get all booking details including car and user info
    cur.execute(
        """
        SELECT 
            bookings.id, 
            bookings.customer_name,
            bookings.customer_email,
            cars.model,
            cars.car_number,
            cars.price_per_day,
            bookings.rental_days,
            bookings.booking_date,
            bookings.status,
            bookings.payment_status
        FROM bookings 
        JOIN cars ON bookings.car_id = cars.id 
        WHERE bookings.id=%s
        """,
        (booking_id,)
    )
    result = cur.fetchone()
    
    if result:
        booking_id = result[0]
        customer_name = result[1]
        customer_email = result[2]
        car_model = result[3]
        car_number = result[4]
        price_per_day = result[5]
        days = result[6] if result[6] else 7
        booking_date = result[7]
        status = result[8]
        payment_status = result[9]
    else:
        price_per_day = 100
        days = 7
        customer_name = "Unknown"
        customer_email = "N/A"
        car_model = "N/A"
        car_number = "N/A"
        booking_date = "N/A"
        status = "N/A"
        payment_status = "N/A"
    
    total_amount = price_per_day * days

    # Update booking payment status and rental days
    cur.execute(
        "UPDATE bookings SET payment_status=%s, status=%s, rental_days=%s WHERE id=%s",
        ('Paid', 'Confirmed', days, booking_id)
    )

    # Update car status to Booked
    cur.execute(
        "UPDATE cars SET status=%s WHERE id=(SELECT car_id FROM bookings WHERE id=%s)",
        ('Booked', booking_id)
    )

    mysql.connection.commit()
    cur.close()

    return render_template(
        "payment_success.html", 
        booking_id=booking_id,
        username=customer_name,
        email=customer_email,
        car_model=car_model,
        car_number=car_number,
        price_per_day=price_per_day,
        rental_days=days,
        total_amount=total_amount,
        booking_date=booking_date
    )

# -----------------------------
# BOOKING HISTORY
# -----------------------------
@app.route('/booking_history')
def booking_history():
    if 'user' not in session:
        return redirect('/login')
    
    username = session['user']
    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT bookings.id, cars.model, cars.car_number, bookings.status, bookings.payment_status, bookings.rental_days, bookings.booking_date FROM bookings JOIN cars ON bookings.car_id = cars.id WHERE bookings.username=%s ORDER BY bookings.booking_date DESC",
        (username,)
    )
    bookings = cur.fetchall()
    cur.close()
    
    return render_template("booking_history.html", bookings=bookings, user=username)

# PAYMENT HISTORY
# -----------------------------
@app.route('/payment_history')
def payment_history():
    if 'user' not in session:
        return redirect('/login')
    
    username = session['user']
    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT bookings.id, cars.model, cars.price_per_day, bookings.rental_days, (cars.price_per_day * bookings.rental_days) as total_paid, bookings.payment_status, bookings.booking_date FROM bookings JOIN cars ON bookings.car_id = cars.id WHERE bookings.username=%s AND bookings.payment_status='Paid' ORDER BY bookings.booking_date DESC",
        (username,)
    )
    payments = cur.fetchall()
    cur.close()
    
    return render_template("payment_history.html", payments=payments, user=username)


# -----------------------------
# API: bookings JSON for current user
# -----------------------------
@app.route('/api/bookings')
def api_bookings():
    if 'user' not in session:
        return jsonify([])
    username = session['user']
    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT bookings.id, cars.model, cars.car_number, bookings.status, bookings.payment_status, bookings.rental_days, bookings.booking_date FROM bookings JOIN cars ON bookings.car_id = cars.id WHERE bookings.username=%s ORDER BY bookings.booking_date DESC",
        (username,)
    )
    rows = cur.fetchall()
    cur.close()
    # Convert to list of dicts
    data = []
    for r in rows:
        data.append({
            'id': r[0], 'model': r[1], 'car_number': r[2], 'status': r[3], 'payment_status': r[4], 'rental_days': r[5], 'booking_date': str(r[6])
        })
    return jsonify(data)


# -----------------------------
# API: payments JSON for current user
# -----------------------------
@app.route('/api/payments')
def api_payments():
    if 'user' not in session:
        return jsonify([])
    username = session['user']
    cur = mysql.connection.cursor()
    cur.execute(
        "SELECT bookings.id, cars.model, cars.price_per_day, bookings.rental_days, (cars.price_per_day * bookings.rental_days) as total_paid, bookings.payment_status, bookings.booking_date FROM bookings JOIN cars ON bookings.car_id = cars.id WHERE bookings.username=%s AND bookings.payment_status='Paid' ORDER BY bookings.booking_date DESC",
        (username,)
    )
    rows = cur.fetchall()
    cur.close()
    data = []
    for r in rows:
        data.append({
            'id': r[0], 'model': r[1], 'price_per_day': float(r[2]) if r[2] is not None else 0, 'rental_days': r[3], 'total_paid': float(r[4]) if r[4] is not None else 0, 'payment_status': r[5], 'booking_date': str(r[6])
        })
    return jsonify(data)


# -----------------------------
@app.route('/export_cars', methods=['GET'])
def export_cars():
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, model, car_number, status FROM cars")
    rows = cur.fetchall()
    cur.close()

    df = pd.DataFrame(rows, columns=['ID', 'Model', 'Car Number', 'Status'])
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Cars')
    output.seek(0)

    return send_file(output, download_name="cars_data.xlsx", as_attachment=True)

# -----------------------------
# RUN SERVER
# -----------------------------
if __name__ == '__main__':
    # for deployed environments remove debug=True and consider using HTTPS
    app.run(debug=True)
