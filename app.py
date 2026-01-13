from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///library.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'auth'
login_manager.login_message_category = 'info'

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    is_admin = db.Column(db.Boolean, default=False)
    date_joined = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    isbn = db.Column(db.String(20))
    genre = db.Column(db.String(50))
    description = db.Column(db.Text)
    status = db.Column(db.String(20), default='available')  # available, requested, borrowed
    cover_image = db.Column(db.String(200), default='default_cover.jpg')
    date_added = db.Column(db.DateTime, default=datetime.utcnow)

class BookRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, approved, rejected
    request_date = db.Column(db.DateTime, default=datetime.utcnow)
    approval_date = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    user = db.relationship('User', backref='book_requests')
    book = db.relationship('Book', backref='requests')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Forms
class LoginForm(FlaskForm):
    username = StringField('Username or Email', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class SignupForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', 
                                    validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Sign Up')

class BookForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired()])
    author = StringField('Author', validators=[DataRequired()])
    isbn = StringField('ISBN')
    genre = SelectField('Genre', choices=[
        ('', 'Select Genre'),
        ('Fiction', 'Fiction'),
        ('Non-Fiction', 'Non-Fiction'),
        ('Science', 'Science'),
        ('Technology', 'Technology'),
        ('Biography', 'Biography'),
        ('History', 'History'),
        ('Fantasy', 'Fantasy'),
        ('Mystery', 'Mystery'),
        ('Romance', 'Romance'),
        ('Horror', 'Horror'),
        ('Children', 'Children'),
        ('Young Adult', 'Young Adult'),
        ('Classic', 'Classic')
    ])
    description = TextAreaField('Description')
    submit = SubmitField('Add Book')

# Routes
@app.route('/')
def home():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('books'))
    return redirect(url_for('auth'))

@app.route('/auth', methods=['GET', 'POST'])
def auth():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('books'))
    
    login_form = LoginForm()
    signup_form = SignupForm()
    
    # Handle login
    if login_form.validate_on_submit() and login_form.submit.data:
        user = User.query.filter((User.username == login_form.username.data) | 
                                (User.email == login_form.username.data)).first()
        if user and user.check_password(login_form.password.data):
            login_user(user)
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('books'))
        else:
            flash('Invalid username/email or password', 'danger')
    
    # Handle signup
    if signup_form.validate_on_submit() and signup_form.submit.data:
        existing_user = User.query.filter((User.username == signup_form.username.data) | 
                                         (User.email == signup_form.email.data)).first()
        if existing_user:
            flash('Username or email already exists', 'danger')
        else:
            user = User(username=signup_form.username.data, email=signup_form.email.data)
            user.set_password(signup_form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('Registered successfully, please login', 'success')
            return redirect(url_for('auth'))
    
    return render_template('auth.html', login_form=login_form, signup_form=signup_form)

@app.route('/books')
@login_required
def books():
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    
    # Get filter parameters
    genre_filter = request.args.get('genre', '')
    author_filter = request.args.get('author', '')
    status_filter = request.args.get('status', '')
    search_query = request.args.get('search', '')
    
    # Debug: Print received filters
    print(f"DEBUG - Filters received:")
    print(f"  Search: '{search_query}'")
    print(f"  Genre: '{genre_filter}'")
    print(f"  Author: '{author_filter}'")
    print(f"  Status: '{status_filter}'")

    # Start with base query
    query = Book.query
    
    # Apply filters
    if genre_filter:
        query = query.filter(Book.genre == genre_filter)
    if author_filter:
        query = query.filter(Book.author.ilike(f'%{author_filter}%'))
    if status_filter:
        query = query.filter(Book.status == status_filter)
    if search_query:
        query = query.filter(Book.title.ilike(f'%{search_query}%'))
    
    books = query.all()
    
    # Get unique genres for filter dropdown
    genres = db.session.query(Book.genre).distinct().all()
    genres = [genre[0] for genre in genres if genre[0]]
    
    return render_template('books.html', books=books, genres=genres, 
                          current_filters={
                              'genre': genre_filter,
                              'author': author_filter,
                              'status': status_filter,
                              'search': search_query
                          })

@app.route('/request_book/<int:book_id>')
@login_required
def request_book(book_id):
    if current_user.is_admin:
        return redirect(url_for('admin_dashboard'))
    
    book = Book.query.get_or_404(book_id)
    
    # Check if book is available
    if book.status != 'available':
        flash('This book is not available for borrowing', 'danger')
        return redirect(url_for('books'))
    
    # Check if user already has a pending request for this book
    existing_request = BookRequest.query.filter_by(
        user_id=current_user.id, 
        book_id=book_id,
        status='pending'
    ).first()
    
    if existing_request:
        flash('You already have a pending request for this book', 'warning')
        return redirect(url_for('books'))
    
    # Create new book request
    book_request = BookRequest(user_id=current_user.id, book_id=book_id)
    book.status = 'requested'
    
    db.session.add(book_request)
    db.session.commit()
    
    flash('Book request submitted successfully! Waiting for admin approval.', 'success')
    return redirect(url_for('books'))

@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if not current_user.is_admin:
        flash('Access denied. Admin privileges required.', 'danger')
        return redirect(url_for('books'))
    
    books = Book.query.all()
    users = User.query.all()
    pending_requests = BookRequest.query.filter_by(status='pending').all()
    book_form = BookForm()
    
    return render_template('admin_dashboard.html', 
                         books=books, 
                         users=users, 
                         pending_requests=pending_requests,
                         book_form=book_form)

@app.route('/admin/add_book', methods=['POST'])
@login_required
def add_book():
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('books'))
    
    form = BookForm()
    if form.validate_on_submit():
        book = Book(
            title=form.title.data,
            author=form.author.data,
            isbn=form.isbn.data,
            genre=form.genre.data,
            description=form.description.data
        )
        db.session.add(book)
        db.session.commit()
        flash('Book added successfully!', 'success')
    else:
        flash('Error adding book. Please check the form.', 'danger')
    
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/delete_book/<int:book_id>')
@login_required
def delete_book(book_id):
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('books'))
    
    book = Book.query.get_or_404(book_id)
    db.session.delete(book)
    db.session.commit()
    flash('Book deleted successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/approve_request/<int:request_id>')
@login_required
def approve_request(request_id):
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('books'))
    
    book_request = BookRequest.query.get_or_404(request_id)
    book = Book.query.get(book_request.book_id)
    
    book_request.status = 'approved'
    book_request.approval_date = datetime.utcnow()
    book.status = 'borrowed'
    
    db.session.commit()
    flash('Book request approved!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/reject_request/<int:request_id>')
@login_required
def reject_request(request_id):
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('books'))
    
    book_request = BookRequest.query.get_or_404(request_id)
    book = Book.query.get(book_request.book_id)
    
    book_request.status = 'rejected'
    book.status = 'available'
    
    db.session.commit()
    flash('Book request rejected!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/return_book/<int:book_id>')
@login_required
def return_book(book_id):
    if not current_user.is_admin:
        flash('Access denied.', 'danger')
        return redirect(url_for('books'))
    
    book = Book.query.get_or_404(book_id)
    
    # Find the approved request for this book
    approved_request = BookRequest.query.filter_by(
        book_id=book_id, 
        status='approved'
    ).first()
    
    if approved_request:
        approved_request.status = 'returned'
    
    book.status = 'available'
    db.session.commit()
    flash('Book returned successfully!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth'))

# Initialize database with admin and sample data
def initialize_database():
    # Create admin user if it doesn't exist
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', email='admin@library.com', is_admin=True)
        admin.set_password('admin123')
        db.session.add(admin)
        print("Admin user created: username='admin', password='admin123'")
    
    # Add sample books if none exist
    if Book.query.count() == 0:
        sample_books = [
            Book(
                title='The Great Gatsby',
                author='F. Scott Fitzgerald',
                isbn='9780743273565',
                genre='Fiction',
                description='A classic novel of the Jazz Age'
            ),
            Book(
                title='To Kill a Mockingbird',
                author='Harper Lee',
                isbn='9780061120084',
                genre='Fiction',
                description='A novel about racial inequality and moral growth'
            ),
            Book(
                title='1984',
                author='George Orwell',
                isbn='9780451524935',
                genre='Science Fiction',
                description='A dystopian social science fiction novel'
            ),
            Book(
                title='Pride and Prejudice',
                author='Jane Austen',
                isbn='9780141439518',
                genre='Romance',
                description='A romantic novel of manners'
            ),
            Book(
                title='The Hobbit',
                author='J.R.R. Tolkien',
                isbn='9780547928227',
                genre='Fantasy',
                description='A fantasy novel about Bilbo Baggins'
            ),
            Book(
                title='Harry Potter and the Sorcerer\'s Stone',
                author='J.K. Rowling',
                isbn='9780590353427',
                genre='Fantasy',
                description='The first book in the Harry Potter series'
            )
        ]
        for book in sample_books:
            db.session.add(book)
        print("Sample books added to database")
    
    db.session.commit()

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        initialize_database()
    app.run(debug=True)