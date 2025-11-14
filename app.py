from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
from functools import wraps
from datetime import datetime
import json

app = Flask(__name__)

# Set a secret key for session management
app.secret_key = os.urandom(24)  # Generate a random secret key for security

# Configure upload folder
UPLOAD_FOLDER = 'static/uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Decorator to check if user is logged in
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            flash("You must be logged in to access this page.", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Home route with pagination
@app.route('/')
@app.route('/page/<int:page>')
def index(page=1):
    per_page = 6  # Number of articles per page
    all_news = load_news()
    # Reverse to show newest first
    all_news.reverse()
    
    total_articles = len(all_news)
    total_pages = (total_articles + per_page - 1) // per_page
    
    start = (page - 1) * per_page
    end = start + per_page
    news = all_news[start:end]
    
    current_year = datetime.now().year
    return render_template('index.html', news=news, page=page, total_pages=total_pages, current_year=current_year)

# News detail route
@app.route('/news/<int:index>')
def news_detail(index):
    all_news = load_news()
    all_news.reverse()  # Show newest first (same order as index page)
    if 0 <= index < len(all_news):
        article = all_news[index]
        return render_template('news_detail.html', article=article, index=index)
    return redirect(url_for('index'))

# Login route
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        # Basic authentication check (use a more secure method in production)
        if username == 'admin' and password == 'password':  # Change these credentials
            session['username'] = username
            return redirect(url_for('admin_panel'))
        else:
            flash("Invalid credentials, please try again.", "danger")

    return render_template('login.html')

# Admin panel route
@app.route('/admin', methods=['GET', 'POST'])
@login_required  # Protect the admin panel route
def admin_panel():
    all_news = load_news()
    all_news.reverse()  # Show newest first
    
    if request.method == 'POST':
        if 'add' in request.form:
            title = request.form.get('title')
            author = request.form.get('author')
            excerpt = request.form.get('excerpt')
            content = request.form.get('content')
            image_url = request.form.get('image_url')
            
            # Handle file upload if provided
            if 'image_file' in request.files:
                file = request.files['image_file']
                if file and file.filename:
                    filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{file.filename}"
                    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                    file.save(filepath)
                    image_url = url_for('static', filename=f'uploads/{filename}')
            
            if not image_url:
                image_url = 'https://via.placeholder.com/800x400?text=No+Image'
            
            date = datetime.now().strftime('%B %d, %Y')
            add_news(title, author, date, image_url, excerpt, content)
            flash("Update added successfully!", "success")
            return redirect(url_for('admin_panel'))

    return render_template('admin_panel.html', news=all_news)

# Delete news article
@app.route('/delete/<int:index>')
@login_required  # Protect delete route
def delete_news(index):
    all_news = load_news()
    all_news.reverse()  # Reverse to match display order
    if 0 <= index < len(all_news):
        del all_news[index]
        all_news.reverse()  # Reverse back before saving
        save_news(all_news)
        flash("Update deleted successfully!", "success")
    return redirect(url_for('admin_panel'))

# Logout route
@app.route('/logout')
@login_required  # Protect logout route
def logout():
    session.pop('username', None)  # Remove user from session
    flash("You have been logged out.", "success")
    return redirect(url_for('login'))

# Functions to manage news articles
def load_news():
    if not os.path.exists('news.json'):
        return []
    try:
        with open('news.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return []

def save_news(news):
    with open('news.json', 'w', encoding='utf-8') as f:
        json.dump(news, f, ensure_ascii=False, indent=2)

def add_news(title, author, date, image_url, excerpt, content):
    news = load_news()
    news.append({
        'title': title,
        'author': author,
        'date': date,
        'image_url': image_url,
        'excerpt': excerpt,
        'content': content
    })
    save_news(news)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
