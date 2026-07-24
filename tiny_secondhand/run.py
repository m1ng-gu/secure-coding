import os
import sqlite3
from functools import wraps
from pathlib import Path
from uuid import uuid4

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import (
    LoginManager,
    current_user,
    login_required,
    login_user,
    logout_user,
)
from sqlalchemy import and_, or_
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from models import (
    DirectMessage,
    GlobalMessage,
    Message,
    Product,
    Report,
    Transaction,
    User,
    db,
)


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
AUTO_BLOCK_REPORT_COUNT = 3

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "dev-secret-key-change-later",
)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///tiny_market.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "로그인이 필요한 기능입니다."


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


@app.before_request
def block_suspended_session():
    if current_user.is_authenticated and current_user.is_blocked:
        logout_user()
        flash("정지된 계정입니다. 관리자에게 문의해주세요.")
        return redirect(url_for("login"))
    return None


def admin_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if not current_user.is_authenticated:
            return login_manager.unauthorized()
        if not current_user.is_admin:
            abort(403)
        return view_function(*args, **kwargs)

    return wrapped_view


def allowed_image(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS
    )


def save_uploaded_image(file_storage):
    if not file_storage or not file_storage.filename:
        return None

    original_name = secure_filename(file_storage.filename)
    if not original_name or not allowed_image(original_name):
        raise ValueError("이미지는 png, jpg, jpeg, gif, webp 형식만 가능합니다.")

    extension = original_name.rsplit(".", 1)[1].lower()
    filename = f"{uuid4().hex}.{extension}"
    file_storage.save(UPLOAD_DIR / filename)
    return filename


def delete_uploaded_image(filename):
    if not filename:
        return
    image_path = UPLOAD_DIR / filename
    try:
        image_path.unlink(missing_ok=True)
    except OSError:
        pass



def remove_product(product):
    """상품과 연결된 문의/신고를 정리하고 거래 기록은 보존한다."""
    Message.query.filter_by(product_id=product.id).delete(synchronize_session=False)
    Report.query.filter_by(product_id=product.id).delete(synchronize_session=False)
    Transaction.query.filter_by(product_id=product.id).update(
        {Transaction.product_id: None},
        synchronize_session=False,
    )
    delete_uploaded_image(product.image_filename)
    db.session.delete(product)


def ensure_legacy_schema():
    """기존 DB가 있어도 bio 컬럼과 새 테이블을 사용할 수 있게 보완한다."""
    database_path = BASE_DIR / "instance" / "tiny_market.db"
    if not database_path.exists():
        return

    connection = sqlite3.connect(database_path)
    try:
        columns = {
            row[1]
            for row in connection.execute("PRAGMA table_info(users)").fetchall()
        }
        if columns and "bio" not in columns:
            connection.execute(
                "ALTER TABLE users ADD COLUMN bio VARCHAR(300) "
                "NOT NULL DEFAULT ''"
            )
            connection.commit()
    finally:
        connection.close()


@app.route("/")
def index():
    keyword = request.args.get("keyword", "").strip()
    category = request.args.get("category", "").strip()
    status = request.args.get("status", "").strip()

    query = Product.query.filter_by(is_hidden=False)
    if keyword:
        query = query.filter(
            or_(
                Product.title.contains(keyword),
                Product.description.contains(keyword),
            )
        )
    if category:
        query = query.filter_by(category=category)
    if status:
        query = query.filter_by(status=status)

    products = query.order_by(Product.created_at.desc()).all()
    return render_template(
        "index.html",
        products=products,
        keyword=keyword,
        category=category,
        status=status,
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        password_confirm = request.form.get("password_confirm", "")

        if not username or not password or not password_confirm:
            flash("모든 항목을 입력해주세요.")
            return render_template("register.html")
        if len(username) < 4 or len(username) > 30:
            flash("아이디는 4자 이상 30자 이하로 입력해주세요.")
            return render_template("register.html")
        if len(password) < 8:
            flash("비밀번호는 8자 이상으로 입력해주세요.")
            return render_template("register.html")
        if password != password_confirm:
            flash("비밀번호가 일치하지 않습니다.")
            return render_template("register.html")
        if User.query.filter_by(username=username).first():
            flash("이미 사용 중인 아이디입니다.")
            return render_template("register.html")

        user = User(
            username=username,
            password_hash=generate_password_hash(password),
        )
        db.session.add(user)
        db.session.commit()
        flash("회원가입이 완료되었습니다. 로그인해주세요.")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = User.query.filter_by(username=username).first()

        if not username or not password:
            flash("아이디와 비밀번호를 모두 입력해주세요.")
        elif user is None or not check_password_hash(user.password_hash, password):
            flash("아이디 또는 비밀번호가 올바르지 않습니다.")
        elif user.is_blocked:
            flash("정지된 계정입니다. 관리자에게 문의해주세요.")
        else:
            login_user(user)
            flash("로그인되었습니다.")
            return redirect(url_for("index"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("로그아웃되었습니다.")
    return redirect(url_for("index"))


@app.route("/users")
@login_required
def user_list():
    keyword = request.args.get("keyword", "").strip()
    query = User.query.filter_by(is_admin=False)
    if keyword:
        query = query.filter(User.username.contains(keyword))
    users = query.order_by(User.username.asc()).all()
    return render_template("users.html", users=users, keyword=keyword)


@app.route("/users/<int:user_id>")
@login_required
def user_profile(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    products = Product.query.filter_by(
        seller_id=user.id,
        is_hidden=False,
    ).order_by(Product.created_at.desc()).all()
    return render_template("user_profile.html", profile_user=user, products=products)


@app.route("/mypage", methods=["GET", "POST"])
@login_required
def mypage():
    if request.method == "POST":
        action = request.form.get("action")

        if action == "update_profile":
            bio = request.form.get("bio", "").strip()
            if len(bio) > 300:
                flash("소개글은 300자 이하로 입력해주세요.")
            else:
                current_user.bio = bio
                db.session.commit()
                flash("소개글을 수정했습니다.")
                return redirect(url_for("mypage"))

        elif action == "update_password":
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            new_password_confirm = request.form.get("new_password_confirm", "")

            if not check_password_hash(current_user.password_hash, current_password):
                flash("현재 비밀번호가 올바르지 않습니다.")
            elif len(new_password) < 8:
                flash("새 비밀번호는 8자 이상이어야 합니다.")
            elif new_password != new_password_confirm:
                flash("새 비밀번호 확인이 일치하지 않습니다.")
            else:
                current_user.password_hash = generate_password_hash(new_password)
                db.session.commit()
                flash("비밀번호를 변경했습니다.")
                return redirect(url_for("mypage"))

    products = Product.query.filter_by(seller_id=current_user.id).order_by(
        Product.created_at.desc()
    ).all()
    transactions = Transaction.query.filter(
        or_(
            Transaction.sender_id == current_user.id,
            Transaction.receiver_id == current_user.id,
        )
    ).order_by(Transaction.created_at.desc()).all()

    return render_template(
        "mypage.html",
        products=products,
        transactions=transactions,
    )


@app.route("/products/create", methods=["GET", "POST"])
@login_required
def create_product():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        price_text = request.form.get("price", "").strip()
        category = request.form.get("category", "").strip()

        if not title or not description or not price_text or not category:
            flash("모든 항목을 입력해주세요.")
            return render_template("create_product.html")
        if len(title) > 100:
            flash("상품명은 100자 이하로 입력해주세요.")
            return render_template("create_product.html")

        try:
            price = int(price_text)
        except ValueError:
            flash("가격은 숫자로 입력해주세요.")
            return render_template("create_product.html")
        if price <= 0:
            flash("가격은 1원 이상이어야 합니다.")
            return render_template("create_product.html")

        try:
            image_filename = save_uploaded_image(request.files.get("image"))
        except ValueError as error:
            flash(str(error))
            return render_template("create_product.html")

        product = Product(
            title=title,
            description=description,
            price=price,
            category=category,
            seller_id=current_user.id,
            image_filename=image_filename,
        )
        db.session.add(product)
        db.session.commit()
        flash("상품이 등록되었습니다.")
        return redirect(url_for("product_detail", product_id=product.id))

    return render_template("create_product.html")


@app.route("/products/<int:product_id>")
def product_detail(product_id):
    product = db.session.get(Product, product_id)
    if product is None or (
        product.is_hidden
        and not (current_user.is_authenticated and current_user.is_admin)
    ):
        abort(404)
    return render_template("product_detail.html", product=product)


@app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)
    if product.seller_id != current_user.id and not current_user.is_admin:
        abort(403)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        price_text = request.form.get("price", "").strip()
        category = request.form.get("category", "").strip()
        status = request.form.get("status", "").strip()

        if not all([title, description, price_text, category, status]):
            flash("모든 항목을 입력해주세요.")
            return render_template("edit_product.html", product=product)
        if status not in {"판매중", "예약중", "판매완료"}:
            flash("올바른 판매 상태를 선택해주세요.")
            return render_template("edit_product.html", product=product)

        try:
            price = int(price_text)
            if price <= 0:
                raise ValueError
        except ValueError:
            flash("가격은 1원 이상의 숫자로 입력해주세요.")
            return render_template("edit_product.html", product=product)

        new_image = request.files.get("image")
        if new_image and new_image.filename:
            try:
                new_filename = save_uploaded_image(new_image)
            except ValueError as error:
                flash(str(error))
                return render_template("edit_product.html", product=product)
            delete_uploaded_image(product.image_filename)
            product.image_filename = new_filename

        product.title = title
        product.description = description
        product.price = price
        product.category = category
        product.status = status
        db.session.commit()
        flash("상품이 수정되었습니다.")
        return redirect(url_for("product_detail", product_id=product.id))

    return render_template("edit_product.html", product=product)


@app.route("/products/<int:product_id>/delete", methods=["POST"])
@login_required
def delete_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)
    if product.seller_id != current_user.id and not current_user.is_admin:
        abort(403)

    remove_product(product)
    db.session.commit()
    flash("상품이 삭제되었습니다.")
    return redirect(url_for("mypage" if not current_user.is_admin else "admin_dashboard"))


@app.route("/products/<int:product_id>/message", methods=["POST"])
@login_required
def send_message(product_id):
    product = db.session.get(Product, product_id)
    if product is None or product.is_hidden:
        abort(404)
    if product.seller_id == current_user.id:
        flash("본인에게는 메시지를 보낼 수 없습니다.")
        return redirect(url_for("product_detail", product_id=product.id))

    content = request.form.get("content", "").strip()
    if not content or len(content) > 1000:
        flash("메시지는 1자 이상 1000자 이하로 입력해주세요.")
        return redirect(url_for("product_detail", product_id=product.id))

    db.session.add(
        Message(
            content=content,
            sender_id=current_user.id,
            receiver_id=product.seller_id,
            product_id=product.id,
        )
    )
    db.session.commit()
    flash("판매자에게 메시지를 보냈습니다.")
    return redirect(url_for("product_detail", product_id=product.id))


@app.route("/messages")
@login_required
def message_list():
    received_messages = Message.query.filter_by(receiver_id=current_user.id).order_by(
        Message.created_at.desc()
    ).all()
    sent_messages = Message.query.filter_by(sender_id=current_user.id).order_by(
        Message.created_at.desc()
    ).all()

    partner_ids = {
        row[0]
        for row in db.session.query(DirectMessage.sender_id)
        .filter(DirectMessage.receiver_id == current_user.id)
        .all()
    }
    partner_ids.update(
        row[0]
        for row in db.session.query(DirectMessage.receiver_id)
        .filter(DirectMessage.sender_id == current_user.id)
        .all()
    )
    chat_partners = User.query.filter(User.id.in_(partner_ids)).all() if partner_ids else []

    return render_template(
        "messages.html",
        received_messages=received_messages,
        sent_messages=sent_messages,
        chat_partners=chat_partners,
    )


@app.route("/chat/user/<int:user_id>", methods=["GET", "POST"])
@login_required
def direct_chat(user_id):
    partner = db.session.get(User, user_id)
    if partner is None:
        abort(404)
    if partner.id == current_user.id:
        flash("본인과는 채팅할 수 없습니다.")
        return redirect(url_for("message_list"))
    if partner.is_blocked:
        flash("정지된 사용자와는 채팅할 수 없습니다.")
        return redirect(url_for("user_profile", user_id=partner.id))

    if request.method == "POST":
        content = request.form.get("content", "").strip()
        if not content or len(content) > 1000:
            flash("메시지는 1자 이상 1000자 이하로 입력해주세요.")
        else:
            db.session.add(
                DirectMessage(
                    content=content,
                    sender_id=current_user.id,
                    receiver_id=partner.id,
                )
            )
            db.session.commit()
            return redirect(url_for("direct_chat", user_id=partner.id))

    messages = DirectMessage.query.filter(
        or_(
            and_(
                DirectMessage.sender_id == current_user.id,
                DirectMessage.receiver_id == partner.id,
            ),
            and_(
                DirectMessage.sender_id == partner.id,
                DirectMessage.receiver_id == current_user.id,
            ),
        )
    ).order_by(DirectMessage.created_at.asc()).all()

    return render_template("direct_chat.html", partner=partner, messages=messages)


@app.route("/chat")
@login_required
def global_chat():
    return render_template("global_chat.html")


@app.route("/api/chat/messages")
@login_required
def global_chat_messages():
    after_id = request.args.get("after_id", 0, type=int)
    messages = GlobalMessage.query.filter(GlobalMessage.id > after_id).order_by(
        GlobalMessage.id.asc()
    ).limit(100).all()
    return jsonify(
        [
            {
                "id": message.id,
                "username": message.user.username,
                "user_id": message.user_id,
                "content": message.content,
                "created_at": message.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for message in messages
        ]
    )


@app.route("/api/chat/messages", methods=["POST"])
@login_required
def send_global_chat_message():
    data = request.get_json(silent=True) or {}
    content = str(data.get("content", "")).strip()
    if not content or len(content) > 500:
        return jsonify({"error": "메시지는 1자 이상 500자 이하로 입력해주세요."}), 400

    message = GlobalMessage(content=content, user_id=current_user.id)
    db.session.add(message)
    db.session.commit()
    return jsonify({"ok": True, "id": message.id})


@app.route("/products/<int:product_id>/report", methods=["GET", "POST"])
@login_required
def report_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None or product.is_hidden:
        abort(404)
    if product.seller_id == current_user.id:
        flash("본인이 등록한 상품은 신고할 수 없습니다.")
        return redirect(url_for("product_detail", product_id=product.id))

    if request.method == "POST":
        reason = request.form.get("reason", "").strip()
        description = request.form.get("description", "").strip()
        allowed_reasons = {"허위 상품", "사기 의심", "금지 품목", "부적절한 내용", "기타"}

        if reason not in allowed_reasons or not description or len(description) > 1000:
            flash("신고 사유와 내용을 올바르게 입력해주세요.")
            return render_template("report_product.html", product=product)

        existing_report = Report.query.filter_by(
            reporter_id=current_user.id,
            product_id=product.id,
        ).first()
        if existing_report:
            flash("이미 신고한 상품입니다.")
            return redirect(url_for("product_detail", product_id=product.id))

        db.session.add(
            Report(
                reason=reason,
                description=description,
                reporter_id=current_user.id,
                product_id=product.id,
            )
        )
        db.session.flush()

        report_count = db.session.query(Report.reporter_id).filter_by(
            product_id=product.id
        ).distinct().count()
        if report_count >= AUTO_BLOCK_REPORT_COUNT:
            product.is_hidden = True
            flash("상품 신고가 접수되었고 누적 신고로 자동 숨김 처리되었습니다.")
        else:
            flash(
                f"상품 신고가 접수되었습니다. "
                f"현재 누적 신고 {report_count}/{AUTO_BLOCK_REPORT_COUNT}회입니다."
            )

        db.session.commit()
        return redirect(url_for("index"))

    return render_template("report_product.html", product=product)


@app.route("/users/<int:user_id>/report", methods=["GET", "POST"])
@login_required
def report_user(user_id):
    target_user = db.session.get(User, user_id)
    if target_user is None:
        abort(404)
    if target_user.id == current_user.id:
        flash("본인은 신고할 수 없습니다.")
        return redirect(url_for("user_profile", user_id=target_user.id))
    if target_user.is_admin:
        flash("관리자 계정은 신고할 수 없습니다.")
        return redirect(url_for("user_profile", user_id=target_user.id))

    if request.method == "POST":
        reason = request.form.get("reason", "").strip()
        description = request.form.get("description", "").strip()
        allowed_reasons = {"사기 의심", "욕설 및 비방", "스팸 메시지", "부적절한 거래", "기타"}

        if reason not in allowed_reasons or not description or len(description) > 1000:
            flash("신고 사유와 내용을 올바르게 입력해주세요.")
            return render_template("report_user.html", target_user=target_user)

        existing_report = Report.query.filter_by(
            reporter_id=current_user.id,
            target_user_id=target_user.id,
        ).first()
        if existing_report:
            flash("이미 신고한 사용자입니다.")
            return redirect(url_for("user_profile", user_id=target_user.id))

        db.session.add(
            Report(
                reason=reason,
                description=description,
                reporter_id=current_user.id,
                target_user_id=target_user.id,
            )
        )
        db.session.flush()

        report_count = db.session.query(Report.reporter_id).filter_by(
            target_user_id=target_user.id
        ).distinct().count()
        if report_count >= AUTO_BLOCK_REPORT_COUNT:
            target_user.is_blocked = True
            flash("사용자 신고가 접수되었고 누적 신고로 계정이 자동 정지되었습니다.")
        else:
            flash(
                f"사용자 신고가 접수되었습니다. "
                f"현재 누적 신고 {report_count}/{AUTO_BLOCK_REPORT_COUNT}회입니다."
            )

        db.session.commit()
        return redirect(url_for("index"))

    return render_template("report_user.html", target_user=target_user)


@app.route("/products/<int:product_id>/buy", methods=["POST"])
@login_required
def buy_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None or product.is_hidden:
        abort(404)
    if product.seller_id == current_user.id:
        flash("본인의 상품은 구매할 수 없습니다.")
    elif product.status != "판매중":
        flash("이미 판매되었거나 구매할 수 없는 상품입니다.")
    elif current_user.balance < product.price:
        flash("잔액이 부족합니다.")
    else:
        try:
            current_user.balance -= product.price
            product.seller.balance += product.price
            product.status = "판매완료"
            db.session.add(
                Transaction(
                    amount=product.price,
                    sender_id=current_user.id,
                    receiver_id=product.seller.id,
                    product_id=product.id,
                )
            )
            db.session.commit()
            flash("구매가 완료되었습니다.")
        except Exception:
            db.session.rollback()
            flash("거래 처리 중 오류가 발생했습니다.")

    return redirect(url_for("product_detail", product_id=product.id))


@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    users = User.query.order_by(User.id.desc()).all()
    products = Product.query.order_by(Product.id.desc()).all()
    transactions = Transaction.query.order_by(Transaction.created_at.desc()).all()
    return render_template(
        "admin_dashboard.html",
        users=users,
        products=products,
        transactions=transactions,
    )


@app.route("/admin/reports")
@login_required
@admin_required
def admin_reports():
    reports = Report.query.order_by(Report.created_at.desc()).all()
    return render_template("admin_reports.html", reports=reports)


def admin_redirect_target():
    return request.referrer or url_for("admin_dashboard")


@app.route("/admin/products/<int:product_id>/hide", methods=["POST"])
@login_required
@admin_required
def admin_hide_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)
    product.is_hidden = True
    db.session.commit()
    flash("상품을 숨김 처리했습니다.")
    return redirect(admin_redirect_target())


@app.route("/admin/products/<int:product_id>/unhide", methods=["POST"])
@login_required
@admin_required
def admin_unhide_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)
    product.is_hidden = False
    db.session.commit()
    flash("상품 숨김을 해제했습니다.")
    return redirect(admin_redirect_target())


@app.route("/admin/products/<int:product_id>/delete", methods=["POST"])
@login_required
@admin_required
def admin_delete_product(product_id):
    product = db.session.get(Product, product_id)
    if product is None:
        abort(404)
    remove_product(product)
    db.session.commit()
    flash("관리자가 상품을 삭제했습니다.")
    return redirect(admin_redirect_target())


@app.route("/admin/reports/<int:report_id>/complete", methods=["POST"])
@login_required
@admin_required
def admin_complete_report(report_id):
    report = db.session.get(Report, report_id)
    if report is None:
        abort(404)
    report.status = "처리완료"
    db.session.commit()
    flash("신고 상태를 처리완료로 변경했습니다.")
    return redirect(url_for("admin_reports"))


@app.route("/admin/users/<int:user_id>/block", methods=["POST"])
@login_required
@admin_required
def admin_block_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    if user.is_admin or user.id == current_user.id:
        flash("관리자 계정은 정지할 수 없습니다.")
    else:
        user.is_blocked = True
        db.session.commit()
        flash(f"{user.username} 사용자를 정지했습니다.")
    return redirect(admin_redirect_target())


@app.route("/admin/users/<int:user_id>/unblock", methods=["POST"])
@login_required
@admin_required
def admin_unblock_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        abort(404)
    if user.is_admin:
        flash("관리자 계정은 변경할 수 없습니다.")
    else:
        user.is_blocked = False
        db.session.commit()
        flash(f"{user.username} 사용자의 정지를 해제했습니다.")
    return redirect(admin_redirect_target())


if __name__ == "__main__":
    with app.app_context():
        ensure_legacy_schema()
        db.create_all()
    app.run(debug=True)
