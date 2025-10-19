# app/models/user.py
from app.extensions import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = "users"

    user_id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(120), nullable=True)
    prenom = db.Column(db.String(120), nullable=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    telephone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column('password', db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    status = db.Column(db.String(20), nullable=False, server_default="pending")
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    # 🔗 Relations
    datasets = db.relationship(
        "Dataset", back_populates="user", cascade="all, delete-orphan"
    )
    training_requests = db.relationship(
        "TrainingRequest", back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)



    notifications = db.relationship(               # notifications reçues
        "Notification",
        foreign_keys="Notification.user_id",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    notifications_as_admin = db.relationship(      # notifications envoyées comme admin
        "Notification",
        foreign_keys="Notification.admin_user_id",
        back_populates="admin_user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User id={self.user_id} email={self.email} role={self.role}>"
