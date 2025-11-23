from datetime import datetime

from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError


# Приложение Flask для простого REST API управления пользователями
app = Flask(__name__)

# Настройки подключения к базе данных SQLite
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///users.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Объект ORM для работы с БД
db = SQLAlchemy(app)


# Модель пользователя, соответствующая таблице users в базе данных
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    role = db.Column(db.String(50), nullable=False, default="user")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    # Вспомогательный метод для преобразования объекта в словарь для JSON
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "email": self.email,
            "role": self.role,
            "created_at": self.created_at.isoformat(),
        }


# Вспомогательная функция для валидации данных пользователя
# require_all_fields=True используется при создании пользователя (все поля обязательны)
# require_all_fields=False используется при обновлении (можно передать только часть полей)

def validate_user_payload(data: dict, require_all_fields: bool = True) -> dict:
    errors = {}
    required_fields = ["first_name", "last_name", "email", "role"]

    if require_all_fields:
        for field in required_fields:
            value = data.get(field)
            if value is None or str(value).strip() == "":
                errors[field] = "Обязательное поле."

    # Простая проверка формата email, если поле присутствует в данных
    if "email" in data and data.get("email") is not None:
        email_value = str(data["email"]).strip()
        if "@" not in email_value or "." not in email_value:
            errors["email"] = "Некорректный формат электронной почты."

    return errors


# Маршрут для отображения HTML-страницы со списком пользователей
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


# Маршрут для получения списка всех пользователей (метод Read - список)
@app.route("/api/users", methods=["GET"])
def get_users():
    users = User.query.all()
    return jsonify([user.to_dict() for user in users]), 200


# Маршрут для получения одного пользователя по его идентификатору (метод Read - один объект)
@app.route("/api/users/<int:user_id>", methods=["GET"])
def get_user(user_id: int):
    user = User.query.get(user_id)
    if user is None:
        return jsonify({"error": "Пользователь не найден"}), 404
    return jsonify(user.to_dict()), 200


# Маршрут для создания нового пользователя (метод Create)
@app.route("/api/users", methods=["POST"])
def create_user():
    if not request.is_json:
        return jsonify({"error": "Тело запроса должно быть в формате JSON"}), 400

    data = request.get_json() or {}

    errors = validate_user_payload(data, require_all_fields=True)
    if errors:
        return jsonify({"errors": errors}), 400

    new_user = User(
        first_name=str(data["first_name"]).strip(),
        last_name=str(data["last_name"]).strip(),
        email=str(data["email"]).strip(),
        role=str(data.get("role", "user")).strip() or "user",
    )

    try:
        db.session.add(new_user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Пользователь с таким email уже существует"}), 400

    return jsonify(new_user.to_dict()), 201


# Маршрут для обновления данных существующего пользователя (метод Update)
@app.route("/api/users/<int:user_id>", methods=["PUT"])
def update_user(user_id: int):
    if not request.is_json:
        return jsonify({"error": "Тело запроса должно быть в формате JSON"}), 400

    data = request.get_json() or {}

    user = User.query.get(user_id)
    if user is None:
        return jsonify({"error": "Пользователь не найден"}), 404

    if not data:
        return jsonify({"error": "Пустое тело запроса"}), 400

    errors = validate_user_payload(data, require_all_fields=False)
    if errors:
        return jsonify({"errors": errors}), 400

    if "first_name" in data:
        user.first_name = str(data["first_name"]).strip()

    if "last_name" in data:
        user.last_name = str(data["last_name"]).strip()

    if "email" in data:
        user.email = str(data["email"]).strip()

    if "role" in data:
        role_value = str(data["role"]).strip()
        if role_value:
            user.role = role_value

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Пользователь с таким email уже существует"}), 400

    return jsonify(user.to_dict()), 200


# Маршрут для удаления пользователя по идентификатору (метод Delete)
@app.route("/api/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id: int):
    user = User.query.get(user_id)
    if user is None:
        return jsonify({"error": "Пользователь не найден"}), 404

    db.session.delete(user)
    db.session.commit()

    # Сообщение в соответствии с примером из ТЗ
    return jsonify({"message": "User deleted successfully"}), 200


# Глобальный обработчик ошибок 500 для возврата ответа в формате JSON
@app.errorhandler(500)
def handle_internal_error(error):
    return jsonify({"error": "Внутренняя ошибка сервера"}), 500


if __name__ == "__main__":
    # Создание таблиц в базе данных, если они ещё не созданы
    with app.app_context():
        db.create_all()

    # Запуск сервера разработки Flask
    app.run(debug=True)
