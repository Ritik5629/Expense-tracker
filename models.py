from datetime import datetime
from flask_login import UserMixin

def init_models(db, bcrypt):
    """Initialize model definitions with db instance"""
    
    class User(db.Model, UserMixin):
        __tablename__ = 'users'
        
        id = db.Column(db.Integer, primary_key=True)
        username = db.Column(db.String(80), unique=True, nullable=False)
        email = db.Column(db.String(120), unique=True, nullable=False)
        password_hash = db.Column(db.String(128), nullable=False)
        first_name = db.Column(db.String(50))
        last_name = db.Column(db.String(50))
        monthly_budget = db.Column(db.Float, default=50000.0)
        currency = db.Column(db.String(3), default='INR')
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        
        expenses = db.relationship('Expense', backref='user', lazy='dynamic', cascade='all, delete-orphan')
        categories = db.relationship('Category', backref='user', lazy='dynamic', cascade='all, delete-orphan')
        
        def set_password(self, password):
            self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        
        def check_password(self, password):
            return bcrypt.check_password_hash(self.password_hash, password)
        
        def to_dict(self):
            return {
                'id': self.id,
                'username': self.username,
                'email': self.email,
                'first_name': self.first_name,
                'last_name': self.last_name,
                'monthly_budget': self.monthly_budget,
                'currency': self.currency
            }

    class Category(db.Model):
        __tablename__ = 'categories'
        
        id = db.Column(db.Integer, primary_key=True)
        name = db.Column(db.String(50), nullable=False)
        description = db.Column(db.String(200))
        color = db.Column(db.String(7), default='#007bff')
        icon = db.Column(db.String(50), default='shopping-cart')
        user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        
        expenses = db.relationship('Expense', backref='category', lazy='dynamic')
        
        def to_dict(self):
            return {
                'id': self.id,
                'name': self.name,
                'description': self.description,
                'color': self.color,
                'icon': self.icon
            }

    class Expense(db.Model):
        __tablename__ = 'expenses'
        
        id = db.Column(db.Integer, primary_key=True)
        amount = db.Column(db.Float, nullable=False)
        description = db.Column(db.String(200), nullable=False)
        date = db.Column(db.Date, nullable=False, default=datetime.utcnow().date)
        category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
        user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
        payment_method = db.Column(db.String(50), default='Cash')
        notes = db.Column(db.Text)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
        
        def to_dict(self):
            return {
                'id': self.id,
                'amount': self.amount,
                'description': self.description,
                'date': self.date.isoformat(),
                'category': self.category.to_dict() if self.category else None,
                'payment_method': self.payment_method,
                'notes': self.notes,
                'created_at': self.created_at.isoformat()
            }
    
    return User, Category, Expense
