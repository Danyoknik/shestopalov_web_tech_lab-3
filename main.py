from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import httpx

app = FastAPI()


templates = Jinja2Templates(directory="templates")

# Налаштування Casdoor (IAM)
CASDOOR_URL = "https://localhost"
CLIENT_ID = "871ada625da12022e6f2"
CLIENT_SECRET = "89a38ed3e9b321cbd3e4323ec2f3f539328695da"
REDIRECT_URI = "http://localhost:8080/callback"


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    # Відображаємо головну сторінку
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/login")
async def login():
    # Крок 1 OIDC: Перенаправлення користувача на сторінку аутентифікації IAM
    auth_url = (
        f"{CASDOOR_URL}/login/oauth/authorize?"
        f"client_id={CLIENT_ID}&"
        f"response_type=code&"
        f"redirect_uri={REDIRECT_URI}&"
        f"scope=read&"
        f"state=casdoor"
    )
    return RedirectResponse(auth_url)


@app.get("/callback")
async def callback(code: str):
    # Крок 2 OIDC: Отримання коду та обмін його на Access Token (Back-channel)
    async with httpx.AsyncClient(verify=False) as client:
        token_res = await client.post(
            f"{CASDOOR_URL}/api/login/oauth/access_token",
            data={
                "grant_type": "authorization_code",
                "client_id": CLIENT_ID,
                "client_secret": CLIENT_SECRET,
                "code": code,
            }
        )

    if token_res.status_code != 200:
        raise HTTPException(status_code=400, detail="Помилка отримання токена")

    token_data = token_res.json()
    access_token = token_data.get("access_token")

    # Зберігаємо токен у Cookie і повертаємо на головну
    response = RedirectResponse(url="/")
    response.set_cookie(key="access_token", value=access_token)
    return response


@app.get("/user-info")
async def get_user_info(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=401, detail="Ви не авторизовані")

    async with httpx.AsyncClient(verify=False) as client:
        user_res = await client.get(
            f"{CASDOOR_URL}/api/userinfo",
            params={"access_token": token}
        )
    return user_res.json()