from flask import render_template, request, jsonify, redirect, send_file, current_app
from flask_login import login_user, logout_user, login_required, current_user
from datetime import datetime, timedelta
from calendar import monthrange
from sqlalchemy import func

def register_routes(app, User, Category, Expense, db):
    """Register all routes with the Flask app"""
    
    from utils import create_default_categories, generate_pdf_report
    
    # ============ Authentication Routes ============
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect('/dashboard.html')
        return render_template('login.html')

    @app.route('/login.html')
    def login_page():
        return render_template('login.html')

    @app.route('/dashboard.html')
    @login_required
    def dashboard():
        return render_template('dashboard.html')

    @app.route('/expenses.html')
    @login_required
    def expenses_page():
        return render_template('expenses.html')

    @app.route('/reports.html')
    @login_required
    def reports_page():
        return render_template('reports.html')

    @app.route('/api/register', methods=['POST'])
    def register():
        try:
            data = request.get_json()
            print(f"Registration attempt: {data.get('username')}")
            
            if User.query.filter_by(username=data['username']).first():
                return jsonify({'error': 'Username already exists'}), 400
            
            if User.query.filter_by(email=data['email']).first():
                return jsonify({'error': 'Email already registered'}), 400
            
            user = User(
                username=data['username'],
                email=data['email'],
                first_name=data.get('first_name', ''),
                last_name=data.get('last_name', '')
            )
            user.set_password(data['password'])
            
            db.session.add(user)
            db.session.flush()
            
            # Create default categories
            categories = create_default_categories(user.id, Category)
            db.session.add_all(categories)
            db.session.commit()
            
            print(f"✅ User registered: {user.username}")
            return jsonify({'message': 'User registered successfully'}), 201
        
        except Exception as e:
            db.session.rollback()
            print(f"❌ Registration error: {str(e)}")
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'Registration failed: {str(e)}'}), 500

    @app.route('/api/login', methods=['POST'])
    def login():
        try:
            data = request.get_json()
            user = User.query.filter_by(username=data['username']).first()
            
            if user and user.check_password(data['password']):
                login_user(user, remember=True)
                print(f"✅ User logged in: {user.username}")
                return jsonify({'message': 'Login successful', 'user': user.to_dict()}), 200
            
            return jsonify({'error': 'Invalid username or password'}), 401
        
        except Exception as e:
            print(f"❌ Login error: {str(e)}")
            return jsonify({'error': 'Login failed'}), 500

    @app.route('/api/logout', methods=['POST'])
    @login_required
    def logout():
        logout_user()
        return jsonify({'message': 'Logged out successfully'}), 200

    @app.route('/api/user', methods=['GET'])
    @login_required
    def get_user():
        return jsonify(current_user.to_dict()), 200

    # ============ Expense Routes ============
    @app.route('/api/expenses', methods=['GET'])
    @login_required
    def get_expenses():
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        category_id = request.args.get('category_id', type=int)
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        query = Expense.query.filter_by(user_id=current_user.id)
        
        if category_id:
            query = query.filter_by(category_id=category_id)
        if start_date:
            query = query.filter(Expense.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
        if end_date:
            query = query.filter(Expense.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
        
        query = query.order_by(Expense.date.desc())
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'expenses': [e.to_dict() for e in pagination.items],
            'total': pagination.total,
            'pages': pagination.pages,
            'current_page': page
        }), 200

    @app.route('/api/expenses', methods=['POST'])
    @login_required
    def create_expense():
        data = request.get_json()
        
        expense = Expense(
            user_id=current_user.id,
            amount=float(data['amount']),
            description=data['description'],
            date=datetime.strptime(data['date'], '%Y-%m-%d').date(),
            category_id=int(data['category_id']),
            payment_method=data.get('payment_method', 'Cash'),
            notes=data.get('notes', '')
        )
        
        db.session.add(expense)
        db.session.commit()
        
        return jsonify({'message': 'Expense created', 'expense': expense.to_dict()}), 201

    @app.route('/api/expenses/<int:expense_id>', methods=['PUT'])
    @login_required
    def update_expense(expense_id):
        expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
        
        if not expense:
            return jsonify({'error': 'Expense not found'}), 404
        
        data = request.get_json()
        
        if 'amount' in data:
            expense.amount = float(data['amount'])
        if 'description' in data:
            expense.description = data['description']
        if 'date' in data:
            expense.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
        if 'category_id' in data:
            expense.category_id = int(data['category_id'])
        if 'payment_method' in data:
            expense.payment_method = data['payment_method']
        if 'notes' in data:
            expense.notes = data['notes']
        
        db.session.commit()
        
        return jsonify({'message': 'Expense updated', 'expense': expense.to_dict()}), 200

    @app.route('/api/expenses/<int:expense_id>', methods=['DELETE'])
    @login_required
    def delete_expense(expense_id):
        expense = Expense.query.filter_by(id=expense_id, user_id=current_user.id).first()
        
        if not expense:
            return jsonify({'error': 'Expense not found'}), 404
        
        db.session.delete(expense)
        db.session.commit()
        
        return jsonify({'message': 'Expense deleted'}), 200

    # ============ Category Routes ============
    @app.route('/api/categories', methods=['GET'])
    @login_required
    def get_categories():
        categories = Category.query.filter_by(user_id=current_user.id).all()
        return jsonify([c.to_dict() for c in categories]), 200

    @app.route('/api/categories', methods=['POST'])
    @login_required
    def create_category():
        data = request.get_json()
        
        category = Category(
            user_id=current_user.id,
            name=data['name'],
            description=data.get('description', ''),
            color=data.get('color', '#007bff'),
            icon=data.get('icon', 'shopping-cart')
        )
        
        db.session.add(category)
        db.session.commit()
        
        return jsonify({'message': 'Category created', 'category': category.to_dict()}), 201

    # ============ Report Routes ============
    @app.route('/api/reports/monthly', methods=['GET'])
    @login_required
    def monthly_report():
        month = request.args.get('month', datetime.now().month, type=int)
        year = request.args.get('year', datetime.now().year, type=int)
        
        _, last_day = monthrange(year, month)
        start_date = datetime(year, month, 1).date()
        end_date = datetime(year, month, last_day).date()
        
        # Total expenses
        total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.date >= start_date,
            Expense.date <= end_date
        ).scalar() or 0
        
        # Transaction count
        count = db.session.query(func.count(Expense.id)).filter(
            Expense.user_id == current_user.id,
            Expense.date >= start_date,
            Expense.date <= end_date
        ).scalar() or 0
        
        # Category breakdown
        category_data = db.session.query(
            Category.name,
            Category.color,
            func.sum(Expense.amount).label('total')
        ).join(Expense).filter(
            Expense.user_id == current_user.id,
            Expense.date >= start_date,
            Expense.date <= end_date
        ).group_by(Category.id).all()
        
        # Daily trend
        daily_data = db.session.query(
            Expense.date,
            func.sum(Expense.amount).label('total')
        ).filter(
            Expense.user_id == current_user.id,
            Expense.date >= start_date,
            Expense.date <= end_date
        ).group_by(Expense.date).order_by(Expense.date).all()
        
        return jsonify({
            'month': month,
            'year': year,
            'total': float(total),
            'count': count,
            'budget': current_user.monthly_budget,
            'remaining': current_user.monthly_budget - float(total),
            'category_breakdown': [
                {'name': c.name, 'color': c.color, 'total': float(c.total)}
                for c in category_data
            ],
            'daily_trend': [
                {'date': d.date.isoformat(), 'total': float(d.total)}
                for d in daily_data
            ]
        }), 200

    @app.route('/api/reports/export/pdf', methods=['GET'])
    @login_required
    def export_pdf():
        month = request.args.get('month', datetime.now().month, type=int)
        year = request.args.get('year', datetime.now().year, type=int)
        
        pdf_buffer = generate_pdf_report(current_user, month, year, Expense)
        
        return send_file(
            pdf_buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'expense_report_{year}_{month}.pdf'
        )

    @app.route('/api/dashboard/stats', methods=['GET'])
    @login_required
    def dashboard_stats():
        today = datetime.now().date()
        month_start = today.replace(day=1)
        
        # This month total
        month_total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.date >= month_start
        ).scalar() or 0
        
        # Today total
        today_total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.date == today
        ).scalar() or 0
        
        # This week total
        week_start = today - timedelta(days=today.weekday())
        week_total = db.session.query(func.sum(Expense.amount)).filter(
            Expense.user_id == current_user.id,
            Expense.date >= week_start
        ).scalar() or 0
        
        # Recent expenses
        recent = Expense.query.filter_by(user_id=current_user.id).order_by(
            Expense.date.desc()
        ).limit(5).all()
        
        return jsonify({
            'month_total': float(month_total),
            'today_total': float(today_total),
            'week_total': float(week_total),
            'budget': current_user.monthly_budget,
            'budget_remaining': current_user.monthly_budget - float(month_total),
            'recent_expenses': [e.to_dict() for e in recent]
        }), 200
    
    print("✅ All routes registered successfully!")
