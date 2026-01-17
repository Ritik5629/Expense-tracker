from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_cors import CORS
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Initialize extensions
db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()

def create_app():
    # Get the base directory (python folder)
    basedir = os.path.abspath(os.path.dirname(__file__))
    # Get parent directory (Expense Tracker folder)
    parent_dir = os.path.dirname(basedir)
    
    print(f"Base directory: {basedir}")
    print(f"Parent directory: {parent_dir}")
    
    # Initialize Flask app with correct paths
    app = Flask(__name__, 
                template_folder=os.path.join(parent_dir, 'html'),
                static_folder=parent_dir,
                static_url_path='')

    # Database setup
    database_dir = os.path.join(parent_dir, 'database')
    os.makedirs(database_dir, exist_ok=True)
    database_path = os.path.join(database_dir, 'expense_tracker.db')

    # Configuration
    app.config['SECRET_KEY'] = 'your-secret-key-change-in-production-2026'
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{database_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {'pool_pre_ping': True}

    # Initialize extensions with app
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'login_page'
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    with app.app_context():
        # Import models
        from models import init_models
        User, Category, Expense = init_models(db, bcrypt)
        
        # Store models in app
        app.config['USER_MODEL'] = User
        app.config['CATEGORY_MODEL'] = Category
        app.config['EXPENSE_MODEL'] = Expense
        
        @login_manager.user_loader
        def load_user(user_id):
            return User.query.get(int(user_id))
        
        # Import and register routes
        from routes import register_routes
        register_routes(app, User, Category, Expense, db)
        
        # Create tables
        db.create_all()
        print("✅ Database initialized successfully!")
        print(f"📁 Database location: {database_path}")
    
    return app

if __name__ == '__main__':
    app = create_app()
    print("\n" + "="*60)
    print("🚀 Smart Expense Tracker - Enterprise Edition")
    print("="*60)
    print("✅ Server running at: http://localhost:5000")
    print("✅ Also accessible at: http://127.0.0.1:5000")
    print("📊 Database: SQLite")
    print("🔐 Authentication: Enabled")
    print("="*60 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=True)
