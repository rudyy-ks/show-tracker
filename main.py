from fastapi import FastAPI, Request, Depends, Form, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime
import os
from models import Base, User, Show, Episode  # Импорт моделей из отдельного файла


# --- Конфигурация БД ---
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Создание таблиц (если их нет)
Base.metadata.create_all(bind=engine)

# --- Приложение FastAPI ---
app = FastAPI()


# Статические файлы
app.mount("/static", StaticFiles(directory="static"), name="static")

# Шаблонизатор
templates = Jinja2Templates(directory="templates")

# Зависимость для сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Маршруты ---

@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db)):
    user_id = request.cookies.get("user_id")
    current_user = None
    shows = []

    if user_id:
        current_user = db.query(User).filter(User.id == int(user_id)).first()
        if current_user:
            shows = db.query(Show).filter(Show.user_id == current_user.id).all()

    return templates.TemplateResponse(
        "index.html",
        {"request": request, "current_user": current_user, "shows": shows}
    )

@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    """Отображает форму входа."""
    return templates.TemplateResponse(
        "login.html", {"request": request, "errors": {}}
    )

@app.post("/login", response_class=HTMLResponse)
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Обрабатывает вход пользователя."""
    errors = {}

    # Поиск пользователя
    db_user = db.query(User).filter(User.username == username).first()
    if not db_user:
        errors["username"] = ["Пользователь не найден."]
    elif db_user.password_hash != password:  # Сравнение в открытом виде (только для тестов!)
        errors["password"] = ["Неверный пароль."]


    if errors:
        return templates.TemplateResponse(
            "login.html", {"request": request, "errors": errors}
        )

    # Успешный вход: устанавливаем cookie
    response = RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
    response.set_cookie(
        key="user_id",
        value=str(db_user.id),
        httponly=True,
        max_age=3600 * 24 * 7,  # 7 дней
        secure=False,  # Для разработки; в продакшене — True
        samesite="lax"
    )
    return response

@app.get("/register", response_class=HTMLResponse)
def register_form(request: Request):
    """Отображает форму регистрации."""
    return templates.TemplateResponse(
        "register.html",
        {"request": request, "form": {}, "errors": {}, "success": None}
    )

@app.post("/register", response_class=HTMLResponse)
def register(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    """Обрабатывает регистрацию пользователя."""
    errors = {}
    form = {"username": username, "email": email}


    # Валидация
    if len(username) < 3:
        errors["username"] = ["Имя пользователя должно быть не короче 3 символов."]
    if "@" not in email:
        errors["email"] = ["Введите корректный email."]
    if len(password) < 6:
        errors["password"] = ["Пароль должен быть не короче 6 символов."]

    # Проверка уникальности
    existing_user = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing_user:
        if existing_user.username == username:
            errors["username"] = ["Это имя пользователя уже занято."]
        if existing_user.email == email:
            errors["email"] = ["Этот email уже зарегистрирован."]

    if errors:
        return templates.TemplateResponse(
            "register.html",
            {"request": request, "form": form, "errors": errors, "success": None}
        )

    # Сохранение пользователя (пароль в открытом виде — только для тестов!)
    db_user = User(
        username=username,
        email=email,
        password_hash=password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    return templates.TemplateResponse(
        "register.html",
        {
            "request": request,
            "form": {},
            "errors": {},
            "success": "Вы успешно зарегистрировались! Теперь можно войти."
        }
    )

@app.post("/logout")
def logout(request: Request):
    """Обрабатывает выход пользователя."""
    response = RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("user_id")
    return response

@app.get("/users/{user_id}", response_class=HTMLResponse)
def read_user(
    request: Request,
    user_id: int,
    db: Session = Depends(get_db)
):
    """Возвращает страницу профиля пользователя."""
    db_user = db.query(User).filter(User.id == user_id).first()
    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден"
        )

    # Получаем список шоу пользователя
    shows = db.query(Show).filter(Show.user_id == user_id).all()

    return templates.TemplateResponse(
        "user.html",
        {
            "request": request,
            "user": db_user,
            "shows": shows
        }
    )

@app.get("/add", response_class=HTMLResponse)
def add_show_form(request: Request, db: Session = Depends(get_db)):
    """Отображает форму добавления нового шоу."""
    # Проверяем авторизацию
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    current_user = db.query(User).filter(User.id == int(user_id)).first()
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    return templates.TemplateResponse(
        "add.html",
        {
            "request": request,
            "current_user": current_user,
            "errors": {}
        }
    )

@app.post("/add", response_class=HTMLResponse)
def add_show(
    request: Request,
    title: str = Form(...),
    url: str = Form(...),
    db: Session = Depends(get_db)
):
    """Обрабатывает отправку формы добавления шоу."""
    # Проверка авторизации
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    current_user = db.query(User).filter(User.id == int(user_id)).first()
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    errors = {}

    # Валидация обязательных полей
    if not title or len(title.strip()) == 0:
        errors["title"] = ["Название шоу обязательно."]
    if not url or len(url.strip()) == 0:
        errors["url"] = ["Адрес сайта обязателен."]
    elif not (url.startswith("http://") or url.startswith("https://")):
        errors["url"] = ["Введите корректный URL (с http:// или https://)."]

    if errors:
        return templates.TemplateResponse(
            "add.html",
            {
                "request": request,
                "current_user": current_user,
                "errors": errors,
                "form_data": {"title": title, "url": url}
            }
        )

    # Создание нового шоу
    new_show = Show(
        title=title.strip(),
        url=url.strip(),
        user_id=current_user.id,
        stat="Смотрю",
        created_at=datetime.utcnow()
    )
    db.add(new_show)
    db.commit()
    db.refresh(new_show)

    # Перенаправление на главную
    return RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/{show_id}/edit", response_class=HTMLResponse)
def edit_show_form(
    request: Request,
    show_id: int,
    db: Session = Depends(get_db)
):
    """Отображает форму редактирования шоу."""
    # Проверка авторизации
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    current_user = db.query(User).filter(User.id == int(user_id)).first()
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)


    # Получение шоу из БД
    show = db.query(Show).filter(
        Show.id == show_id,
        Show.user_id == current_user.id  # важно!
    ).first()
    if not show:
        raise HTTPException(status_code=404, detail="Шоу не найдено")

    return templates.TemplateResponse(
        "edit.html",
        {
            "request": request,
            "current_user": current_user,
            "show": show,
            "errors": {}
        }
    )



@app.post("/{show_id}/edit", response_class=HTMLResponse)
def edit_show(
    request: Request,
    show_id: int,
    title: str = Form(...),
    url: str = Form(...),
    stat: str = Form(...),
    db: Session = Depends(get_db)
):
    """Обрабатывает сохранение изменённого шоу."""
    # Проверка авторизации
    user_id = request.cookies.get("user_id")
    if not user_id:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    current_user = db.query(User).filter(User.id == int(user_id)).first()
    if not current_user:
        return RedirectResponse("/login", status_code=status.HTTP_303_SEE_OTHER)

    # Получение шоу из БД
    show = db.query(Show).filter(
        Show.id == show_id,
        Show.user_id == current_user.id  # важно!
    ).first()
    if not show:
        raise HTTPException(status_code=404, detail="Шоу не найдено")

    errors = {}

    # Валидация полей
    if not title or len(title.strip()) == 0:
        errors["title"] = ["Название шоу обязательно."]
    if not url or len(url.strip()) == 0:
        errors["url"] = ["Адрес сайта обязателен."]
    elif not (url.startswith("http://") or url.startswith("https://")):
        errors["url"] = ["Введите корректный URL (с http:// или https://)."]
    if stat not in ["Смотрю", "Заброшено", "Закончено"]:
        errors["stat"] = ["Неверный статус."]

    if errors:
        return templates.TemplateResponse(
            "edit.html",
            {
                "request": request,
                "current_user": current_user,
                "show": show,
                "errors": errors
            }
        )

    # Обновление шоу
    show.title = title.strip()
    show.url = url.strip()
    show.stat = stat
    db.commit()

    # Перенаправление на главную
    return RedirectResponse("/", status_code=status.HTTP_303_SEE_OTHER)

