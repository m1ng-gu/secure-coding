from datetime import datetime

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(30), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    bio = db.Column(db.String(300), nullable=False, default="")
    balance = db.Column(db.Integer, nullable=False, default=100000)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)
    is_blocked = db.Column(db.Boolean, nullable=False, default=False)

    def __repr__(self):
        return f"<User {self.username}>"


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="판매중")
    image_filename = db.Column(db.String(255), nullable=True)
    is_hidden = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    seller_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    seller = db.relationship(
        "User",
        backref=db.backref("products", lazy=True),
    )

    def __repr__(self):
        return f"<Product {self.title}>"


class Message(db.Model):
    """상품 상세 페이지에서 판매자에게 보내는 기존 문의 메시지."""

    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)

    sender = db.relationship(
        "User",
        foreign_keys=[sender_id],
        backref="sent_messages",
    )
    receiver = db.relationship(
        "User",
        foreign_keys=[receiver_id],
        backref="received_messages",
    )
    product = db.relationship("Product", backref="messages")

    def __repr__(self):
        return f"<Message {self.id}>"


class DirectMessage(db.Model):
    """사용자 간 1대1 채팅 메시지."""

    __tablename__ = "direct_messages"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    sender = db.relationship(
        "User",
        foreign_keys=[sender_id],
        backref="sent_direct_messages",
    )
    receiver = db.relationship(
        "User",
        foreign_keys=[receiver_id],
        backref="received_direct_messages",
    )


class GlobalMessage(db.Model):
    """전체 사용자 채팅 메시지."""

    __tablename__ = "global_messages"

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    user = db.relationship("User", backref="global_messages")


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    amount = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True)

    sender = db.relationship(
        "User",
        foreign_keys=[sender_id],
        backref="sent_transactions",
    )
    receiver = db.relationship(
        "User",
        foreign_keys=[receiver_id],
        backref="received_transactions",
    )
    product = db.relationship("Product", backref="transactions")

    def __repr__(self):
        return f"<Transaction {self.id}>"


class Report(db.Model):
    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)
    reason = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="접수")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=True)
    target_user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    reporter = db.relationship(
        "User",
        foreign_keys=[reporter_id],
        backref="submitted_reports",
    )
    product = db.relationship("Product", backref="reports")
    target_user = db.relationship(
        "User",
        foreign_keys=[target_user_id],
        backref="received_reports",
    )

    def __repr__(self):
        return f"<Report {self.id}>"
