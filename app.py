from datetime import datetime, timedelta
from getpass import getpass
import os
import secrets

from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_login import (LoginManager, UserMixin, current_user, login_required,
                         login_user, logout_user)
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import CSRFProtect
from werkzeug.security import check_password_hash, generate_password_hash

# Load local .env files. Production platforms should inject secrets as environment variables.
load_dotenv()

APP_ENV = os.getenv('APP_ENV', 'development').lower()
DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///cafe.db')
SECRET_KEY = os.getenv('SECRET_KEY', '')
COOKIE_SECURE = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'

if APP_ENV == 'production':
    if len(SECRET_KEY) < 32:
        raise RuntimeError('Production requires a SECRET_KEY with at least 32 characters.')
    if not DATABASE_URL.startswith(('postgresql://', 'postgresql+psycopg://')):
        raise RuntimeError('Production requires PostgreSQL in DATABASE_URL.')
    if not COOKIE_SECURE:
        raise RuntimeError('Production requires COOKIE_SECURE=true and HTTPS.')
elif not SECRET_KEY:
    # Local-only fallback; sessions become invalid when the process restarts.
    SECRET_KEY = secrets.token_hex(32)

app = Flask(__name__)
app.config.update(
    SECRET_KEY=SECRET_KEY,
    SQLALCHEMY_DATABASE_URI=DATABASE_URL,
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=(APP_ENV == 'production' or COOKIE_SECURE),
    REMEMBER_COOKIE_HTTPONLY=True,
    REMEMBER_COOKIE_SECURE=(APP_ENV == 'production' or COOKIE_SECURE),
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
    WTF_CSRF_TIME_LIMIT=3600,
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)

db = SQLAlchemy(app)
csrf = CSRFProtect(app)
login_manager = LoginManager(app)
login_manager.login_view = 'admin_login'
login_manager.login_message_category = 'error'


class Admin(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)


class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name_fa = db.Column(db.String(100), nullable=False)
    name_en = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    products = db.relationship('Product', backref='category', lazy=True)


class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name_fa = db.Column(db.String(120), nullable=False)
    name_en = db.Column(db.String(120), nullable=False)
    description_fa = db.Column(db.Text, default='')
    description_en = db.Column(db.Text, default='')
    price_afn = db.Column(db.Integer, nullable=False)
    image_url = db.Column(db.String(500), default='')
    available = db.Column(db.Boolean, default=True)
    category_id = db.Column(db.Integer, db.ForeignKey('category.id'), nullable=False)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.Text, nullable=False)
    note = db.Column(db.Text, default='')
    total_afn = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    items = db.relationship('OrderItem', backref='order', cascade='all, delete-orphan', lazy=True)


class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price_afn = db.Column(db.Integer, nullable=False)


class Reservation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    guests = db.Column(db.Integer, nullable=False)
    reservation_date = db.Column(db.String(20), nullable=False)
    reservation_time = db.Column(db.String(10), nullable=False)
    note = db.Column(db.Text, default='')
    status = db.Column(db.String(30), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Admin, int(user_id))


T = {
    'fa': {
        'home': 'خانه', 'menu': 'منو', 'story': 'داستان ما', 'reserve': 'رزرو میز',
        'contact': 'تماس', 'cart': 'سبد خرید', 'checkout': 'ثبت سفارش',
        'hero_title': 'لحظه‌های خوب، با یک فنجان قهوه',
        'hero_text': 'قهوه تازه، فضای آرام و لحظاتی برای ماندن.',
        'view_menu': 'مشاهده منو', 'popular': 'پیشنهادهای محبوب',
        'add': 'افزودن', 'afn': 'افغانی', 'name': 'نام و نام خانوادگی',
        'phone': 'شماره تماس', 'address': 'آدرس تحویل', 'note': 'یادداشت',
        'submit_order': 'ثبت سفارش', 'empty_cart': 'سبد خرید شما خالی است.',
        'guests': 'تعداد نفرات', 'date': 'تاریخ', 'time': 'ساعت',
        'submit_reservation': 'ارسال درخواست رزرو'
    },
    'en': {
        'home': 'Home', 'menu': 'Menu', 'story': 'Our Story', 'reserve': 'Reserve',
        'contact': 'Contact', 'cart': 'Cart', 'checkout': 'Checkout',
        'hero_title': 'Beautiful moments, over a cup of coffee',
        'hero_text': 'Fresh coffee, a calm atmosphere and moments to stay.',
        'view_menu': 'Explore menu', 'popular': 'Popular selections',
        'add': 'Add', 'afn': 'AFN', 'name': 'Full name',
        'phone': 'Phone number', 'address': 'Delivery address', 'note': 'Note',
        'submit_order': 'Place order', 'empty_cart': 'Your cart is empty.',
        'guests': 'Number of guests', 'date': 'Date', 'time': 'Time',
        'submit_reservation': 'Submit reservation'
    }
}


def lang():
    value = session.get('lang', 'fa')
    return value if value in ('fa', 'en') else 'fa'


def cart_items():
    cart = session.get('cart', {})
    items, total = [], 0
    for product_id, quantity in cart.items():
        product = db.session.get(Product, int(product_id))
        if product and product.available:
            subtotal = product.price_afn * int(quantity)
            total += subtotal
            items.append({'product': product, 'quantity': int(quantity), 'subtotal': subtotal})
    return items, total


@app.after_request
def add_security_headers(response):
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'SAMEORIGIN')
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    response.headers.setdefault('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
    if APP_ENV == 'production':
        response.headers.setdefault('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
    return response


@app.context_processor
def inject_globals():
    current_lang = lang()
    return {
        'lang': current_lang,
        'dir': 'rtl' if current_lang == 'fa' else 'ltr',
        't': T[current_lang],
        'cart_count': sum(session.get('cart', {}).values()),
    }


@app.route('/set-language/<language>')
def set_language(language):
    if language in ('fa', 'en'):
        session['lang'] = language
    return redirect(request.referrer or url_for('index'))


@app.route('/')
def index():
    products = Product.query.filter_by(available=True).limit(6).all()
    return render_template('index.html', products=products)


@app.route('/menu')
def menu():
    categories = Category.query.order_by(Category.id).all()
    category_slug = request.args.get('category')
    products = Product.query.filter_by(available=True)
    if category_slug:
        category = Category.query.filter_by(slug=category_slug).first()
        if category:
            products = products.filter_by(category_id=category.id)
    return render_template('menu.html', categories=categories, products=products.all())


@app.route('/cart/add/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    product = db.session.get(Product, product_id)
    if not product or not product.available:
        abort(404)
    cart = session.get('cart', {})
    key = str(product_id)
    cart[key] = int(cart.get(key, 0)) + 1
    session['cart'] = cart
    flash('Product added to cart.' if lang() == 'en' else 'محصول به سبد خرید اضافه شد.', 'success')
    return redirect(request.referrer or url_for('menu'))


@app.route('/cart')
def cart():
    items, total = cart_items()
    return render_template('cart.html', items=items, total=total)


@app.route('/cart/remove/<int:product_id>', methods=['POST'])
def remove_from_cart(product_id):
    cart = session.get('cart', {})
    cart.pop(str(product_id), None)
    session['cart'] = cart
    return redirect(url_for('cart'))


@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    items, total = cart_items()
    if request.method == 'POST':
        if not items:
            flash(T[lang()]['empty_cart'], 'error')
            return redirect(url_for('cart'))
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        if len(name) < 2 or len(phone) < 7 or len(address) < 5:
            flash('Please complete all required fields.' if lang() == 'en' else 'لطفاً همهٔ اطلاعات الزامی را تکمیل کنید.', 'error')
            return render_template('checkout.html', items=items, total=total)
        order = Order(customer_name=name, phone=phone, address=address,
                      note=request.form.get('note', '').strip(), total_afn=total)
        db.session.add(order)
        db.session.flush()
        for item in items:
            db.session.add(OrderItem(order_id=order.id, product_id=item['product'].id,
                                     quantity=item['quantity'], unit_price_afn=item['product'].price_afn))
        db.session.commit()
        session.pop('cart', None)
        flash(('Order #%d was submitted.' if lang() == 'en' else 'سفارش شمارهٔ %d ثبت شد.') % order.id, 'success')
        return redirect(url_for('index'))
    return render_template('checkout.html', items=items, total=total)


@app.route('/reservation', methods=['GET', 'POST'])
def reservation():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        guests = request.form.get('guests', type=int)
        date = request.form.get('date', '').strip()
        time = request.form.get('time', '').strip()
        if len(name) < 2 or len(phone) < 7 or not guests or guests < 1 or guests > 20 or not date or not time:
            flash('Please complete all required fields.' if lang() == 'en' else 'لطفاً همهٔ اطلاعات الزامی را تکمیل کنید.', 'error')
        else:
            try:
                reservation_day = datetime.strptime(date, '%Y-%m-%d').date()
                datetime.strptime(time, '%H:%M')
            except ValueError:
                flash('Choose a valid date and time.' if lang() == 'en' else 'تاریخ یا ساعت معتبر وارد کنید.', 'error')
            else:
                if reservation_day < datetime.utcnow().date():
                    flash('Reservation date must not be in the past.' if lang() == 'en' else 'تاریخ رزرو نمی‌تواند در گذشته باشد.', 'error')
                else:
                    db.session.add(Reservation(customer_name=name, phone=phone, guests=guests,
                                               reservation_date=date, reservation_time=time,
                                               note=request.form.get('note', '').strip()))
                    db.session.commit()
                    flash('Your request was received; the cafe must confirm availability.' if lang() == 'en' else 'درخواست شما ثبت شد؛ تأیید نهایی ظرفیت باید توسط کافه انجام شود.', 'success')
                    return redirect(url_for('reservation'))
    return render_template('reservation.html')


@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))
    if request.method == 'POST':
        admin = Admin.query.filter_by(username=request.form.get('username', '').strip()).first()
        if admin and check_password_hash(admin.password_hash, request.form.get('password', '')):
            login_user(admin)
            return redirect(url_for('admin_dashboard'))
        flash('Invalid username or password.' if lang() == 'en' else 'نام کاربری یا رمز اشتباه است.', 'error')
    return render_template('admin_login.html')


@app.route('/admin/logout', methods=['POST'])
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/admin')
@login_required
def admin_dashboard():
    return render_template('admin.html',
                           orders=Order.query.order_by(Order.created_at.desc()).all(),
                           reservations=Reservation.query.order_by(Reservation.created_at.desc()).all(),
                           products=Product.query.order_by(Product.id).all())


@app.route('/admin/order/<int:order_id>/status', methods=['POST'])
@login_required
def update_order_status(order_id):
    order = db.session.get(Order, order_id) or abort(404)
    status = request.form.get('status')
    if status in ('pending', 'confirmed', 'completed', 'cancelled'):
        order.status = status
        db.session.commit()
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/reservation/<int:reservation_id>/status', methods=['POST'])
@login_required
def update_reservation_status(reservation_id):
    reservation_record = db.session.get(Reservation, reservation_id) or abort(404)
    status = request.form.get('status')
    if status in ('pending', 'confirmed', 'cancelled'):
        reservation_record.status = status
        db.session.commit()
    return redirect(url_for('admin_dashboard'))


def prompt_password():
    password = getpass('New admin password (minimum 12 characters): ')
    confirmation = getpass('Confirm password: ')
    if len(password) < 12:
        raise SystemExit('Password must contain at least 12 characters.')
    if password != confirmation:
        raise SystemExit('Passwords do not match.')
    return password


@app.cli.command('init-db')
def init_db():
    """Create database tables for a new local installation."""
    db.create_all()
    print('Database tables are ready.')


@app.cli.command('seed')
def seed():
    """Add sample menu data. This command does not create an admin account."""
    db.create_all()
    if not Category.query.first():
        categories = [
            Category(name_fa='نوشیدنی گرم', name_en='Hot drinks', slug='hot'),
            Category(name_fa='نوشیدنی سرد', name_en='Cold drinks', slug='cold'),
            Category(name_fa='دسر و شیرینی', name_en='Desserts', slug='desserts'),
        ]
        db.session.add_all(categories)
        db.session.flush()
        products = [
            ('لاته کارامل', 'Caramel Latte', 'اسپرسو، شیر بخار داده‌شده و کارامل', 'Espresso, steamed milk and caramel', 220, 'https://images.unsplash.com/photo-1572449043416-55f4685c9bb7?auto=format&fit=crop&w=900&q=85', 'hot'),
            ('کاپوچینو کلاسیک', 'Classic Cappuccino', 'اسپرسو غلیظ، فوم شیر نرم', 'Rich espresso with soft milk foam', 180, 'https://images.unsplash.com/photo-1534778101976-62847782c213?auto=format&fit=crop&w=900&q=85', 'hot'),
            ('آیس لاته وانیل', 'Vanilla Iced Latte', 'اسپرسو، شیر و طعم وانیل', 'Espresso, milk and vanilla', 240, 'https://images.unsplash.com/photo-1461023058943-07fcbe16d735?auto=format&fit=crop&w=900&q=85', 'cold'),
            ('چیزکیک توت‌فرنگی', 'Strawberry Cheesecake', 'خامه، بیسکویت و توت تازه', 'Creamy cheese, biscuit and fresh berries', 260, 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=900&q=85', 'desserts'),
        ]
        for fa, en, fa_desc, en_desc, price, image, slug in products:
            category = Category.query.filter_by(slug=slug).first()
            db.session.add(Product(name_fa=fa, name_en=en, description_fa=fa_desc,
                                   description_en=en_desc, price_afn=price,
                                   image_url=image, category_id=category.id))
    db.session.commit()
    print('Sample menu data is ready. Create an administrator with: flask --app app create-admin')


@app.cli.command('create-admin')
def create_admin():
    """Interactively create an admin without putting its password in source control."""
    db.create_all()
    username = input('Admin username: ').strip()
    if len(username) < 3:
        raise SystemExit('Username must contain at least 3 characters.')
    if Admin.query.filter_by(username=username).first():
        raise SystemExit('That username already exists. Use set-admin-password to rotate it.')
    password = prompt_password()
    db.session.add(Admin(username=username, password_hash=generate_password_hash(password)))
    db.session.commit()
    print('Administrator created.')


@app.cli.command('set-admin-password')
def set_admin_password():
    """Interactively rotate an existing admin password."""
    username = input('Admin username: ').strip()
    admin = Admin.query.filter_by(username=username).first()
    if not admin:
        raise SystemExit('Administrator not found.')
    admin.password_hash = generate_password_hash(prompt_password())
    db.session.commit()
    print('Administrator password updated.')


if __name__ == '__main__':
    app.run(host='127.0.0.1' if APP_ENV != 'production' else '0.0.0.0',
            port=int(os.getenv('PORT', 5000)),
            debug=(APP_ENV != 'production' and os.getenv('FLASK_DEBUG', 'false').lower() == 'true'))
