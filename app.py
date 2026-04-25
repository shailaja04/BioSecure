from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash
from utils.db_config import get_db_connection, close_db_connection
import utils.face_utils as face_utils
app = Flask(__name__)
app.secret_key = "super_secret_biosecure_key" 

# --- START PAGE ---
@app.route('/')
def index():
    # If already logged in, skip straight to the dashboard
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

# --- REGISTRATION FLOW ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Look for the Base64 string from the hidden input field (Live Webcam)
        face_image_data = request.form.get('face_image_base64')

        if not username or not password or not face_image_data:
            flash('Please fill out all fields and capture your face.')
            return redirect(request.url)

        hashed_password = generate_password_hash(password)

        # Extract Face Features - pass is_base64=True!
        face_template, msg = face_utils.extract_features(face_image_data, is_base64=True)
        if not face_template:
            flash(msg) 
            return redirect(request.url)

        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM USER WHERE username = %s", (username,))
                if cursor.fetchone():
                    flash('Username already exists.')
                    return redirect(request.url)
                
                # Insert User
                cursor.execute("INSERT INTO USER (username, password) VALUES (%s, %s)", (username, hashed_password))
                user_id = cursor.lastrowid
                
                # Insert Face Data 
                # We encode the base64 string to bytes so it saves correctly in the BLOB column
                cursor.execute("INSERT INTO FACE_DATA (user_id, face_image, face_template) VALUES (%s, %s, %s)", 
                               (user_id, face_image_data.encode('utf-8'), face_template))
                conn.commit()
                
                # Automatically log the user in after registration!
                session['user_id'] = user_id
                session['username'] = username
                
                return redirect(url_for('dashboard'))
                
            except Exception as e:
                flash(f'Database error: {e}')
                conn.rollback()
            finally:
                close_db_connection(conn, cursor)
        else:
            flash('Database connection failed.')

    return render_template('register.html')

# --- LOGIN FLOW (FACE ONLY) ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # Look for the Base64 string from the hidden input field
        face_image_data = request.form.get('face_image_base64')
        
        if not face_image_data:
            flash('No face captured. Please look at the camera.')
            return redirect(request.url)

        conn = get_db_connection()
        if conn:
            try:
                cursor = conn.cursor(dictionary=True)
                # Fetch ALL face templates from the database
                cursor.execute("SELECT user_id, face_template FROM FACE_DATA")
                all_stored_faces = [(row['user_id'], row['face_template']) for row in cursor.fetchall()]
                
                if not all_stored_faces:
                    flash('No users registered in the system yet.')
                    return redirect(request.url)

                # Pass live Base64 image and all stored templates to our matching function
                matched_user_id, msg = face_utils.find_matching_face(face_image_data, all_stored_faces)
                
                if matched_user_id:
                    # Face matched! Fetch the username to greet them
                    cursor.execute("SELECT username FROM USER WHERE user_id = %s", (matched_user_id,))
                    user = cursor.fetchone()
                    
                    # Set session to log them in
                    session['user_id'] = matched_user_id
                    session['username'] = user['username']
                    return redirect(url_for('dashboard'))
                else:
                    flash(msg) # Shows "Face not recognized"
                    return redirect(request.url)
                    
            except Exception as e:
                flash(f'Database error: {e}')
            finally:
                close_db_connection(conn, cursor)

    return render_template('login.html')

# --- DASHBOARD (THE "APP OPENS" PAGE) ---
@app.route('/dashboard')
def dashboard():
    # Protect this page: if not logged in, kick them back to start
    if 'user_id' not in session:
        flash('Please log in to access the application.')
        return redirect(url_for('index'))
        
    return render_template('dashboard.html', username=session['username'])

# --- LOGOUT ---
@app.route('/logout')
def logout():
    # Clear the session
    session.clear()
    flash('You have been successfully logged out.')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)