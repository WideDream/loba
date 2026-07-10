import os
import json
from pathlib import Path
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-to-a-long-random-string')

PORT = int(os.environ.get('PORT', '5000'))
HOST = os.environ.get('HOST', '0.0.0.0')

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'data'
DATA_FILE = DATA_DIR / 'data.json'
USERS_FILE = DATA_DIR / 'users.json'

CURRENCY_OPTIONS = {
    'RWF': 'FRw',
    'USD': '$',
    'EUR': '€',
}

DEFAULT_DATA = {
    'salary': 0.0,
    'currency': 'RWF',
    'income_categories': ['Salary', 'Bonus', 'Other'],
    'expense_categories': ['Rent', 'Food', 'Transport', 'Other'],
    'incomes': [],
    'expenses': [],
    'loans': [],
}


def _ensure_storage():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if USERS_FILE.exists():
        return

    legacy_data = {}
    if DATA_FILE.exists():
        try:
            with DATA_FILE.open('r', encoding='utf-8') as handle:
                legacy_data = json.load(handle)
        except (json.JSONDecodeError, OSError):
            legacy_data = {}

    profile = {
        'salary': legacy_data.get('salary', DEFAULT_DATA['salary']),
        'currency': legacy_data.get('currency', DEFAULT_DATA['currency']),
        'income_categories': legacy_data.get('income_categories', DEFAULT_DATA['income_categories']),
        'expense_categories': legacy_data.get('expense_categories', DEFAULT_DATA['expense_categories']),
        'incomes': legacy_data.get('incomes', DEFAULT_DATA['incomes']),
        'expenses': legacy_data.get('expenses', DEFAULT_DATA['expenses']),
        'loans': [],
    }
    users = {
        'admin': {
            'password_hash': generate_password_hash('admin123'),
            **profile,
        }
    }
    save_users(users)


def load_users():
    _ensure_storage()
    with USERS_FILE.open('r', encoding='utf-8') as handle:
        return json.load(handle)


def save_users(users):
    with USERS_FILE.open('w', encoding='utf-8') as handle:
        json.dump(users, handle, indent=2)


def get_current_username():
    return session.get('username')


def get_current_user_data():
    username = get_current_username()
    if not username:
        return None
    users = load_users()
    return users.get(username)


def save_current_user_data(data):
    username = get_current_username()
    if not username:
        return
    users = load_users()
    users[username] = data
    save_users(users)


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not get_current_username():
            flash('Please log in to continue.', 'warning')
            return redirect(url_for('index'))
        return view_func(*args, **kwargs)

    wrapped.__name__ = view_func.__name__
    return wrapped


@app.route('/', methods=['GET'])
def index():
    username = get_current_username()
    if not username:
        return render_template('index.html', logged_in=False, user=None)

    data = get_current_user_data()
    if not data:
        flash('Your account could not be found. Please log in again.', 'warning')
        session.pop('username', None)
        return redirect(url_for('index'))

    total_income = sum(item['amount'] for item in data.get('incomes', []))
    total_expense = sum(item['amount'] for item in data.get('expenses', []))
    balance = data.get('salary', 0.0) + total_income - total_expense
    currency = data.get('currency', DEFAULT_DATA['currency'])
    currency_symbol = CURRENCY_OPTIONS.get(currency, '$')

    return render_template(
        'index.html',
        logged_in=True,
        user=username,
        salary=data.get('salary', 0.0),
        currency=currency,
        currency_symbol=currency_symbol,
        currency_options=CURRENCY_OPTIONS,
        income_categories=data.get('income_categories', DEFAULT_DATA['income_categories']),
        expense_categories=data.get('expense_categories', DEFAULT_DATA['expense_categories']),
        incomes=data.get('incomes', []),
        expenses=data.get('expenses', []),
        loans=data.get('loans', []),
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
    )


@app.route('/register', methods=['POST'])
def register():
    username = request.form.get('username', '').strip().lower()
    password = request.form.get('password', '').strip()
    confirm_password = request.form.get('confirm_password', '').strip()

    if not username or not password:
        flash('Username and password are required.', 'warning')
        return redirect(url_for('index'))

    if password != confirm_password:
        flash('Passwords do not match.', 'warning')
        return redirect(url_for('index'))

    users = load_users()
    if username in users:
        flash('That username already exists. Please choose another one.', 'warning')
        return redirect(url_for('index'))

    users[username] = {
        'password_hash': generate_password_hash(password),
        **{
            key: value.copy() if isinstance(value, list) else value
            for key, value in DEFAULT_DATA.items()
        },
    }
    save_users(users)
    session['username'] = username
    flash(f'Welcome, {username}! Your account is ready.', 'success')
    return redirect(url_for('index'))


@app.route('/login', methods=['POST'])
def login():
    username = request.form.get('username', '').strip().lower()
    password = request.form.get('password', '').strip()

    if not username or not password:
        flash('Enter both username and password.', 'warning')
        return redirect(url_for('index'))

    users = load_users()
    user = users.get(username)
    if not user or not check_password_hash(user.get('password_hash', ''), password):
        flash('Invalid username or password.', 'warning')
        return redirect(url_for('index'))

    session['username'] = username
    flash(f'Welcome back, {username}.', 'success')
    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    session.pop('username', None)
    flash('You have been logged out.', 'success')
    return redirect(url_for('index'))


@app.route('/save_salary', methods=['POST'])
@login_required
def save_salary():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    salary = request.form.get('salary', '0').strip()
    currency = request.form.get('currency', data.get('currency', DEFAULT_DATA['currency']))
    if currency not in CURRENCY_OPTIONS:
        currency = DEFAULT_DATA['currency']

    try:
        data['salary'] = float(salary)
        data['currency'] = currency
        save_current_user_data(data)
        flash('Base salary and currency updated successfully.', 'success')
    except ValueError:
        flash('Please enter a valid salary amount.', 'warning')
    return redirect(url_for('index'))


@app.route('/add_entry', methods=['POST'])
@login_required
def add_entry():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    entry_type = request.form.get('entry_type')
    description = request.form.get('description', '').strip()
    category = request.form.get('category', '').strip()
    new_category = request.form.get('new_category', '').strip()
    amount = request.form.get('amount', '0').strip()
    try:
        amount_value = float(amount)
    except ValueError:
        amount_value = 0.0

    if not description:
        flash('Please enter a description for the entry.', 'warning')
        return redirect(url_for('index'))

    if new_category:
        category = new_category
        if entry_type == 'income' and category not in data.get('income_categories', []):
            data.setdefault('income_categories', []).append(category)
        elif entry_type == 'expense' and category not in data.get('expense_categories', []):
            data.setdefault('expense_categories', []).append(category)

    if not category:
        flash('Please choose or add a category.', 'warning')
        return redirect(url_for('index'))

    entry = {'description': description, 'category': category, 'amount': amount_value}

    if entry_type == 'income':
        data.setdefault('incomes', []).append(entry)
    elif entry_type == 'expense':
        data.setdefault('expenses', []).append(entry)

    save_current_user_data(data)
    flash('Entry added successfully.', 'success')
    return redirect(url_for('index'))


@app.route('/edit_entry', methods=['POST'])
@login_required
def edit_entry():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    entry_type = request.form.get('entry_type')
    index = int(request.form.get('index', -1))
    description = request.form.get('description', '').strip()
    category = request.form.get('category', '').strip()
    new_category = request.form.get('new_category', '').strip()
    amount = request.form.get('amount', '0').strip()
    try:
        amount_value = float(amount)
    except ValueError:
        amount_value = 0.0

    if new_category:
        category = new_category
        if entry_type == 'income' and category not in data.get('income_categories', []):
            data.setdefault('income_categories', []).append(category)
        elif entry_type == 'expense' and category not in data.get('expense_categories', []):
            data.setdefault('expense_categories', []).append(category)

    if not category:
        flash('Please choose or add a category.', 'warning')
        return redirect(url_for('index'))

    if entry_type == 'income' and 0 <= index < len(data.get('incomes', [])):
        data['incomes'][index] = {'description': description, 'category': category, 'amount': amount_value}
        flash('Income entry updated.', 'success')
    elif entry_type == 'expense' and 0 <= index < len(data.get('expenses', [])):
        data['expenses'][index] = {'description': description, 'category': category, 'amount': amount_value}
        flash('Expense entry updated.', 'success')
    else:
        flash('Unable to update entry. Please try again.', 'warning')

    save_current_user_data(data)
    return redirect(url_for('index'))


@app.route('/add_category', methods=['POST'])
@login_required
def add_category():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    category_type = request.form.get('category_type')
    category_name = request.form.get('category_name', '').strip()

    if not category_name:
        flash('Please enter a category name.', 'warning')
        return redirect(url_for('index'))

    if category_type == 'income':
        categories = data.setdefault('income_categories', DEFAULT_DATA['income_categories'])
    elif category_type == 'expense':
        categories = data.setdefault('expense_categories', DEFAULT_DATA['expense_categories'])
    else:
        flash('Invalid category type.', 'warning')
        return redirect(url_for('index'))

    if category_name in categories:
        flash('That category already exists.', 'warning')
        return redirect(url_for('index'))

    categories.append(category_name)
    save_current_user_data(data)
    flash('Category added successfully.', 'success')
    return redirect(url_for('index'))


@app.route('/delete_category', methods=['POST'])
@login_required
def delete_category():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    category_type = request.form.get('category_type')
    category_name = request.form.get('category_name', '').strip()

    if category_type == 'income':
        categories = data.get('income_categories', [])
        in_use = any(entry['category'] == category_name for entry in data.get('incomes', []))
    elif category_type == 'expense':
        categories = data.get('expense_categories', [])
        in_use = any(entry['category'] == category_name for entry in data.get('expenses', []))
    else:
        flash('Invalid category type.', 'warning')
        return redirect(url_for('index'))

    if category_name not in categories:
        flash('Category not found.', 'warning')
    elif in_use:
        flash('Cannot remove a category that is still in use.', 'warning')
    else:
        categories.remove(category_name)
        save_current_user_data(data)
        flash('Category removed successfully.', 'success')

    return redirect(url_for('index'))


@app.route('/delete_entry', methods=['POST'])
@login_required
def delete_entry():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    entry_type = request.form.get('entry_type')
    index = int(request.form.get('index', -1))

    if entry_type == 'income' and 0 <= index < len(data.get('incomes', [])):
        data['incomes'].pop(index)
        flash('Income deleted successfully.', 'success')
    elif entry_type == 'expense' and 0 <= index < len(data.get('expenses', [])):
        data['expenses'].pop(index)
        flash('Expense entry deleted successfully.', 'success')
    else:
        flash('Unable to delete entry. Try again.', 'warning')

    save_current_user_data(data)
    return redirect(url_for('index'))


@app.route('/loans/add', methods=['POST'])
@login_required
def add_loan():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    name = request.form.get('name', '').strip()
    amount = request.form.get('amount', '0').strip()
    due_date = request.form.get('due_date', '').strip()
    status = request.form.get('status', 'active').strip()
    notes = request.form.get('notes', '').strip()

    if not name:
        flash('Loan recipient name is required.', 'warning')
        return redirect(url_for('index'))

    try:
        amount_value = float(amount)
    except ValueError:
        flash('Enter a valid loan amount.', 'warning')
        return redirect(url_for('index'))

    data.setdefault('loans', []).append({
        'name': name,
        'amount': amount_value,
        'due_date': due_date,
        'status': status,
        'notes': notes,
    })
    save_current_user_data(data)
    flash('Loan record added successfully.', 'success')
    return redirect(url_for('index'))


@app.route('/loans/edit', methods=['POST'])
@login_required
def edit_loan():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    index = int(request.form.get('loan_index', -1))
    name = request.form.get('name', '').strip()
    amount = request.form.get('amount', '0').strip()
    due_date = request.form.get('due_date', '').strip()
    status = request.form.get('status', 'active').strip()
    notes = request.form.get('notes', '').strip()

    if not name:
        flash('Loan recipient name is required.', 'warning')
        return redirect(url_for('index'))

    try:
        amount_value = float(amount)
    except ValueError:
        flash('Enter a valid loan amount.', 'warning')
        return redirect(url_for('index'))

    loans = data.get('loans', [])
    if 0 <= index < len(loans):
        loans[index] = {
            'name': name,
            'amount': amount_value,
            'due_date': due_date,
            'status': status,
            'notes': notes,
        }
        flash('Loan record updated successfully.', 'success')
    else:
        flash('Unable to update the selected loan record.', 'warning')

    save_current_user_data(data)
    return redirect(url_for('index'))


@app.route('/loans/delete', methods=['POST'])
@login_required
def delete_loan():
    data = get_current_user_data()
    if not data:
        flash('Your account is unavailable. Please log in again.', 'warning')
        return redirect(url_for('index'))

    index = int(request.form.get('loan_index', -1))
    loans = data.get('loans', [])
    if 0 <= index < len(loans):
        loans.pop(index)
        flash('Loan record removed successfully.', 'success')
    else:
        flash('Unable to remove the selected loan record.', 'warning')

    save_current_user_data(data)
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=PORT, debug=False)
