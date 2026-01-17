from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from datetime import datetime
from calendar import monthrange
import io

def create_default_categories(user_id, Category):
    """Create default expense categories for new user"""
    default_categories = [
        {'name': 'Food & Dining', 'color': '#FF6384', 'icon': 'utensils', 'description': 'Food, restaurants, groceries'},
        {'name': 'Transportation', 'color': '#36A2EB', 'icon': 'car', 'description': 'Fuel, public transport, taxi'},
        {'name': 'Shopping', 'color': '#FFCE56', 'icon': 'shopping-bag', 'description': 'Clothes, electronics, misc'},
        {'name': 'Entertainment', 'color': '#4BC0C0', 'icon': 'film', 'description': 'Movies, games, hobbies'},
        {'name': 'Bills & Utilities', 'color': '#9966FF', 'icon': 'file-invoice', 'description': 'Electricity, water, internet'},
        {'name': 'Healthcare', 'color': '#FF9F40', 'icon': 'heartbeat', 'description': 'Medical, medicines, insurance'},
        {'name': 'Education', 'color': '#FF6384', 'icon': 'graduation-cap', 'description': 'Books, courses, tuition'},
        {'name': 'Other', 'color': '#C9CBCF', 'icon': 'ellipsis-h', 'description': 'Miscellaneous expenses'}
    ]
    
    categories = []
    for cat_data in default_categories:
        category = Category(
            name=cat_data['name'],
            color=cat_data['color'],
            icon=cat_data['icon'],
            description=cat_data['description'],
            user_id=user_id
        )
        categories.append(category)
    
    return categories

def generate_pdf_report(user, month, year, Expense):
    """Generate PDF expense report"""
    from app import db
    from sqlalchemy import func
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
    
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph(f"<b>Expense Report - {month}/{year}</b>", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 20))
    
    # User info
    user_info = f"<b>Name:</b> {user.first_name} {user.last_name}<br/><b>Email:</b> {user.email}<br/><b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    story.append(Paragraph(user_info, styles['Normal']))
    story.append(Spacer(1, 20))
    
    # Get expenses
    _, last_day = monthrange(year, month)
    start_date = datetime(year, month, 1).date()
    end_date = datetime(year, month, last_day).date()
    
    expenses = Expense.query.filter(
        Expense.user_id == user.id,
        Expense.date >= start_date,
        Expense.date <= end_date
    ).order_by(Expense.date.desc()).all()
    
    total = sum(e.amount for e in expenses)
    
    # Summary
    summary_data = [
        ['Total Expenses', f'₹{total:.2f}'],
        ['Transactions', str(len(expenses))],
        ['Budget', f'₹{user.monthly_budget:.2f}'],
        ['Remaining', f'₹{user.monthly_budget - total:.2f}']
    ]
    
    summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('ALIGN', (1, 0), (-1, -1), 'RIGHT')
    ]))
    
    story.append(Paragraph("<b>Summary</b>", styles['Heading2']))
    story.append(summary_table)
    story.append(Spacer(1, 20))
    
    # Expenses table
    expense_data = [['Date', 'Category', 'Description', 'Amount']]
    for e in expenses:
        expense_data.append([
            e.date.strftime('%Y-%m-%d'),
            e.category.name,
            e.description[:30],
            f'₹{e.amount:.2f}'
        ])
    
    expense_table = Table(expense_data, colWidths=[1.2*inch, 1.5*inch, 2.5*inch, 1*inch])
    expense_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    
    story.append(Paragraph("<b>Expenses</b>", styles['Heading2']))
    story.append(expense_table)
    
    doc.build(story)
    buffer.seek(0)
    return buffer
