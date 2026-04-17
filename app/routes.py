import json
import os

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from . import db
from .models import Book, CartItem, Genre, Order, OrderItem, Review, User


def seed_data():
    if Book.query.first():
        return

    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    path = os.path.join(base_dir, "books_catalog(1).json")

    if not os.path.exists(path):
        return

    with open(path, encoding="utf-8") as file:
        books = json.load(file)

    for item in books:
        genre_name = item.get("genre", "Без жанра").strip()
        genre = Genre.query.filter_by(name=genre_name).first()

        if not genre:
            genre = Genre(name=genre_name)
            db.session.add(genre)

        book = Book(
            title=item.get("title", "").strip(),
            author=item.get("author", "").strip(),
            price=float(item.get("price", 0)),
            year=int(item.get("year", 0)),
            description=item.get("description", "").strip(),
            cover=item.get("cover", "").strip(),
            rating=float(item.get("rating", 0)),
        )
        book.genres.append(genre)
        db.session.add(book)

    db.session.commit()


def get_cart_items(user):
    return (
        CartItem.query.filter_by(user_id=user.id)
        .join(Book)
        .order_by(CartItem.id.desc())
        .all()
    )


def get_cart_total(cart_items):
    return round(sum(item.subtotal for item in cart_items), 2)


def register_routes(app):
    @app.context_processor
    def inject_cart_count():
        if current_user.is_authenticated:
            count = sum(item.quantity for item in get_cart_items(current_user))
        else:
            count = 0
        return {"cart_count": count}

    @app.route("/")
    def index():
        page = request.args.get("page", 1, type=int)
        books = Book.query.order_by(Book.id.asc()).paginate(page=page, per_page=12)
        return render_template("index.html", books=books)

    @app.route("/book/<int:book_id>", methods=["GET", "POST"])
    def book_detail(book_id):
        book = Book.query.get_or_404(book_id)

        if request.method == "POST":
            if not current_user.is_authenticated:
                flash("Чтобы оставить отзыв, сначала войдите в аккаунт.", "warning")
                return redirect(url_for("login"))

            text = request.form.get("text", "").strip()
            rating_raw = request.form.get("rating", "").strip()

            if not text:
                flash("Текст отзыва не может быть пустым.", "danger")
                return redirect(url_for("book_detail", book_id=book.id))

            try:
                rating = int(rating_raw)
            except ValueError:
                flash("Оценка должна быть числом от 1 до 5.", "danger")
                return redirect(url_for("book_detail", book_id=book.id))

            if rating < 1 or rating > 5:
                flash("Оценка должна быть от 1 до 5.", "danger")
                return redirect(url_for("book_detail", book_id=book.id))

            review = Review(text=text, rating=rating, user_id=current_user.id, book_id=book.id)
            db.session.add(review)
            db.session.commit()

            flash("Отзыв добавлен.", "success")
            return redirect(url_for("book_detail", book_id=book.id))

        return render_template("book.html", book=book)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if current_user.is_authenticated:
            return redirect(url_for("index"))

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not name or not email or not password or not confirm_password:
                flash("Заполните все поля.", "danger")
                return render_template("register.html")

            if "@" not in email or "." not in email:
                flash("Введите корректный email.", "danger")
                return render_template("register.html")

            if len(password) < 6:
                flash("Пароль должен быть не короче 6 символов.", "danger")
                return render_template("register.html")

            if password != confirm_password:
                flash("Пароли не совпадают.", "danger")
                return render_template("register.html")

            existing_user = User.query.filter_by(email=email).first()
            if existing_user:
                flash("Пользователь с таким email уже существует.", "warning")
                return render_template("register.html")

            user = User(name=name, email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()

            flash("Регистрация успешна. Теперь войдите в аккаунт.", "success")
            return redirect(url_for("login"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("index"))

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not email or not password:
                flash("Введите email и пароль.", "danger")
                return render_template("login.html")

            user = User.query.filter_by(email=email).first()
            if user is None or not user.check_password(password):
                flash("Неверный email или пароль.", "danger")
                return render_template("login.html")

            login_user(user)
            flash("Вы успешно вошли в аккаунт.", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("index"))

        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        logout_user()
        flash("Вы вышли из аккаунта.", "info")
        return redirect(url_for("index"))

    @app.route("/cart")
    @login_required
    def cart():
        cart_items = get_cart_items(current_user)
        cart_total = get_cart_total(cart_items)
        return render_template("cart.html", cart_items=cart_items, cart_total=cart_total)

    @app.route("/cart/add/<int:book_id>", methods=["POST"])
    @login_required
    def add_to_cart(book_id):
        book = Book.query.get_or_404(book_id)
        quantity = request.form.get("quantity", 1, type=int)
        if quantity < 1:
            quantity = 1

        cart_item = CartItem.query.filter_by(user_id=current_user.id, book_id=book.id).first()
        if cart_item:
            cart_item.quantity += quantity
        else:
            cart_item = CartItem(user_id=current_user.id, book_id=book.id, quantity=quantity)
            db.session.add(cart_item)

        db.session.commit()
        flash(f'Книга "{book.title}" добавлена в корзину.', "success")
        return redirect(request.referrer or url_for("index"))

    @app.route("/cart/update/<int:item_id>", methods=["POST"])
    @login_required
    def update_cart_item(item_id):
        item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        quantity = request.form.get("quantity", 1, type=int)

        if quantity <= 0:
            db.session.delete(item)
            flash("Товар удалён из корзины.", "info")
        else:
            item.quantity = quantity
            flash("Количество обновлено.", "success")

        db.session.commit()
        return redirect(url_for("cart"))

    @app.route("/cart/remove/<int:item_id>", methods=["POST"])
    @login_required
    def remove_cart_item(item_id):
        item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
        db.session.delete(item)
        db.session.commit()
        flash("Товар удалён из корзины.", "info")
        return redirect(url_for("cart"))

    @app.route("/checkout", methods=["GET", "POST"])
    @login_required
    def checkout():
        cart_items = get_cart_items(current_user)
        if not cart_items:
            flash("Корзина пуста. Сначала добавьте книги.", "warning")
            return redirect(url_for("index"))

        cart_total = get_cart_total(cart_items)

        if request.method == "POST":
            customer_name = request.form.get("customer_name", "").strip()
            customer_email = request.form.get("customer_email", "").strip().lower()
            address = request.form.get("address", "").strip()

            if not customer_name or not customer_email or not address:
                flash("Заполните все поля для оформления заказа.", "danger")
                return render_template(
                    "checkout.html",
                    cart_items=cart_items,
                    cart_total=cart_total,
                    form_data={
                        "customer_name": customer_name,
                        "customer_email": customer_email,
                        "address": address,
                    },
                )

            order = Order(
                user_id=current_user.id,
                customer_name=customer_name,
                customer_email=customer_email,
                address=address,
                total_amount=cart_total,
            )
            db.session.add(order)
            db.session.flush()

            for item in cart_items:
                db.session.add(
                    OrderItem(
                        order_id=order.id,
                        book_id=item.book_id,
                        quantity=item.quantity,
                        price=item.book.price,
                    )
                )
                db.session.delete(item)

            db.session.commit()
            flash(f"Заказ №{order.id} успешно оформлен.", "success")
            return redirect(url_for("order_success", order_id=order.id))

        return render_template(
            "checkout.html",
            cart_items=cart_items,
            cart_total=cart_total,
            form_data={
                "customer_name": current_user.name,
                "customer_email": current_user.email,
                "address": "",
            },
        )

    @app.route("/order-success/<int:order_id>")
    @login_required
    def order_success(order_id):
        order = Order.query.filter_by(id=order_id, user_id=current_user.id).first_or_404()
        return render_template("order_success.html", order=order)

    @app.route("/orders")
    @login_required
    def orders():
        user_orders = (
            Order.query.filter_by(user_id=current_user.id)
            .order_by(Order.created_at.desc())
            .all()
        )
        return render_template("orders.html", orders=user_orders)
