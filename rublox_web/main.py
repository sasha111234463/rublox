from fastapi import FastAPI, Request, Form, HTTPException, Cookie, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import json
import os
import hashlib
import secrets
from datetime import datetime
import logging

# Логирование
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rublox")

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

USERS_FILE = "data/users.json"
GAMES_FILE = "data/games.json"


# Загрузка данных
def load_json(filename):
    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_json(data, filename):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


users = load_json(USERS_FILE)
games = load_json(GAMES_FILE)


# Хэш пароля с солью
def hash_password_with_salt(password: str) -> tuple:
    salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100_000)
    return pwd_hash.hex(), salt


def verify_password(stored_hash: str, stored_salt: str, password: str) -> bool:
    pwd_hash = hashlib.pbkdf2_hmac('sha256', password.encode(), stored_salt.encode(), 100_000)
    return pwd_hash.hex() == stored_hash


# Валидация ввода
def validate_input(text: str, field_name: str, min_len: int, max_len: int):
    if not text:
        raise HTTPException(status_code=400, detail=f"{field_name} не может быть пустым")
    if len(text) < min_len:
        raise HTTPException(status_code=400, detail=f"{field_name}: минимум {min_len} символ")
    if len(text) > max_len:
        raise HTTPException(status_code=400, detail=f"{field_name}: максимум {max_len} символов")
    return text.strip()


# Проверка силы пароля
def is_strong_password(password: str) -> bool:
    return (len(password) >= 6 and
            any(c.isdigit() for c in password) and
            any(c.isalpha() for c in password))


# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Главная страница
@app.get("/", response_class=HTMLResponse)
async def home(request: Request, session_id: str = Cookie(None)):
    user = next((u for u in users if u["session_id"] == session_id), None)
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "user": user, "games": games}
    )


# Страница авторизации
@app.get("/auth", response_class=HTMLResponse)
async def auth_page(request: Request):
    return templates.TemplateResponse("auth.html", {"request": request})


# Регистрация
@app.post("/register")
async def register(username: str = Form(...), password: str = Form(...)):
    username = validate_input(username, "Логин", 3, 20)
    password = validate_input(password, "Пароль", 6, 100)

    if not is_strong_password(password):
        raise HTTPException(
            status_code=400,
            detail="Пароль должен содержать буквы и цифры, минимум 6 символов"
        )

    if any(u["username"].lower() == username.lower() for u in users):
        raise HTTPException(status_code=400, detail="Пользователь уже существует")

    pwd_hash, salt = hash_password_with_salt(password)
    user = {
        "id": len(users) + 1,
        "username": username,
        "password_hash": pwd_hash,
        "salt": salt,
        "created_at": datetime.now().isoformat(),
        "avatar": "/static/img/avatar_default.png",
        "session_id": ""
    }
    users.append(user)
    save_json(users, USERS_FILE)
    logger.info(f"Пользователь {username} зарегистрирован")
    return JSONResponse({"message": "Регистрация успешна!"})


# Вход
@app.post("/login")
async def login(username: str = Form(...), password: str = Form(...)):
    username = validate_input(username, "Логин", 3, 20)
    password = validate_input(password, "Пароль", 6, 100)

    user = next((u for u in users if u["username"].lower() == username.lower()), None)
    if user and verify_password(user["password_hash"], user["salt"], password):
        session_id = hashlib.sha256((username + str(datetime.now())).encode()).hexdigest()
        user["session_id"] = session_id
        save_json(users, USERS_FILE)
        response = Response(status_code=303)
        response.headers["Location"] = "/"
        response.set_cookie(
            key="session_id",
            value=session_id,
            httponly=True,
            secure=False,
            samesite="lax"
        )
        logger.info(f"Пользователь {username} вошёл в систему")
        return response
    raise HTTPException(status_code=401, detail="Неверный логин или пароль")


# Выход
@app.get("/logout")
async def logout(response: Response):
    response = Response(status_code=303)
    response.headers["Location"] = "/auth"
    response.delete_cookie("session_id")
    return response


# Редактор игр
@app.get("/editor", response_class=HTMLResponse)
async def editor(request: Request, session_id: str = Cookie(None)):
    user = next((u for u in users if u["session_id"] == session_id), None)
    if not user:
        return templates.RedirectResponse("/auth")
    return templates.TemplateResponse("game_editor.html", {"request": request, "user": user})


# Сохранение игры
@app.post("/save_game")
async def save_game(
        title: str = Form(...),
        description: str = Form(...),
        map_data: str = Form(...)
):
    # Валидация входных данных
    title = validate_input(title, "Название игры", 3, 100)
    description = validate_input(description, "Описание игры", 10, 500)

    # Проверка и парсинг JSON карты
    try:
        map_data_json = json.loads(map_data)
        # Простая проверка структуры карты
        if not isinstance(map_data_json, list):
            raise HTTPException(status_code=400, detail="Данные карты должны быть массивом")
        for block in map_data_json:
            if not all(k in block for k in ("x", "y", "width", "height", "color")):
                raise HTTPException(status_code=400, detail="Неверный формат блока карты")
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Некорректные данные карты (ошибка JSON)")

    # Создание новой игры
    game = {
        "id": len(games) + 1,
        "title": title,
        "description": description,
        "map_data": map_data_json,
        "author_id": 1,  # В реальной версии — из сессии пользователя
        "created_at": datetime.now().isoformat()
    }
    games.append(game)
    save_json(games, GAMES_FILE)
    logger.info(f"Игра '{title}' сохранена (ID: {game['id']})")

    return JSONResponse({
        "message": "Игра сохранена!",
        "game_id": game["id"]
    })


# Экран игры
@app.get("/play/{game_id}", response_class=HTMLResponse)
async def play_game(request: Request, game_id: int):
    game = next((g for g in games if g["id"] == game_id), None)
    if not game:
        raise HTTPException(status_code=404, detail="Игра не найдена")
    return templates.TemplateResponse(
        "play_game.html",
        {"request": request, "game": game}
    )


# API для списка игр
@app.get("/api/games")
async def get_games():
    return JSONResponse(games)


# API для конкретной игры
@app.get("/api/game/{game_id}")
async def get_game(game_id: int):
    game = next((g for g in games if g["id"] == game_id), None)
    if not game:
        raise HTTPException(status_code=404, detail="Игра не найдена")
    return JSONResponse(game)


# Обработка ошибки 404
@app.exception_handler(404)
async def not_found(request, exc):
    return templates.TemplateResponse(
        "404.html",
        {"request": request},
        status_code=404
    )


# Точка входа для Vercel (если нужно)
def handler(event, context):
    return app(event, context)
