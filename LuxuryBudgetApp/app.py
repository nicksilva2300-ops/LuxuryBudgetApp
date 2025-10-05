from flask import Flask, render_template, request, redirect
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from collections import defaultdict

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///budget.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# -----------------------------
# Database model
# -----------------------------
class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    description = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    date = db.Column(db.String(10), nullable=False)

with app.app_context():
    db.create_all()

# -----------------------------
# Helper function for dashboard
# -----------------------------
def calculate_totals():
    transactions = Transaction.query.all()
    total_income = sum(t.amount for t in transactions if t.category == "Income")
    total_expense = sum(t.amount for t in transactions if t.category != "Income")
    balance = total_income - total_expense

    # Expenses by category (excluding Income)
    categories = defaultdict(float)
    for t in transactions:
        if t.category != "Income":
            categories[t.category] += t.amount

    return total_income, total_expense, balance, categories

# -----------------------------
# Dashboard
# -----------------------------
@app.route('/')
@app.route('/dashboard')
def dashboard():
    total_income, total_expense, balance, categories = calculate_totals()
    return render_template('dashboard.html',
                           total_income=total_income,
                           total_expense=total_expense,
                           balance=balance,
                           categories=categories)

# -----------------------------
# Transactions
# -----------------------------
@app.route('/transactions', methods=['GET','POST'])
def transactions():
    if request.method == 'POST':
        description = request.form['description']
        amount = float(request.form['amount'])
        category = request.form['category']
        date = request.form['date']
        new_transaction = Transaction(description=description, amount=amount, category=category, date=date)
        db.session.add(new_transaction)
        db.session.commit()
        return redirect('/transactions')
    
    all_transactions = Transaction.query.order_by(Transaction.date.desc()).all()
    return render_template('transactions.html', transactions=all_transactions)

@app.route('/edit/<int:id>', methods=['GET','POST'])
def edit_transaction(id):
    t = Transaction.query.get_or_404(id)
    if request.method == 'POST':
        t.description = request.form['description']
        t.amount = float(request.form['amount'])
        t.category = request.form['category']
        t.date = request.form['date']
        db.session.commit()
        return redirect('/transactions')
    return render_template('edit_transaction.html', t=t)

@app.route('/delete/<int:id>')
def delete_transaction(id):
    t = Transaction.query.get_or_404(id)
    db.session.delete(t)
    db.session.commit()
    return redirect('/transactions')

# -----------------------------
# Budgets
# -----------------------------
@app.route('/budgets')
def budgets():
    # Example budget limits per category
    budget_limits = {
        "Rent": 1500,
        "Food": 600,
        "Transport": 300,
        "Entertainment": 400,
        "Other": 500
    }

    spent = defaultdict(float)
    remaining = defaultdict(float)
    transactions = Transaction.query.all()
    for t in transactions:
        if t.category in budget_limits:
            spent[t.category] += t.amount

    for cat in budget_limits:
        remaining[cat] = max(budget_limits[cat] - spent[cat], 0)

    return render_template('budgets.html',
                           budget_limits=budget_limits,
                           spent=spent,
                           remaining=remaining)

# -----------------------------
# Reports
# -----------------------------
@app.route('/reports')
def reports():
    # Monthly report for Income and Expenses
    monthly = defaultdict(lambda: {'Income':0, 'Expense':0})
    transactions = Transaction.query.all()
    for t in transactions:
        month = t.date[:7]  # YYYY-MM
        if t.category == "Income":
            monthly[month]['Income'] += t.amount
        else:
            monthly[month]['Expense'] += t.amount

    months = sorted(monthly.keys())
    income_data = [monthly[m]['Income'] for m in months]
    expense_data = [monthly[m]['Expense'] for m in months]

    return render_template('reports.html',
                           months=months,
                           income_data=income_data,
                           expense_data=expense_data)

# -----------------------------
# Run the app
# -----------------------------
if __name__ == '__main__':
    app.run(debug=True)
