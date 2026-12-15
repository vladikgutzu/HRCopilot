from fastapi import APIRouter, HTTPException, Request, Response, status

from app.api.dependencies import AppSettings, CsrfAuth, CurrentAuth, Db
from app.core.rate_limit import check_rate
from app.schemas.foundation import LoginRequest, UserSummary
from app.services.auth import authenticate, revoke_session, start_session

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=UserSummary)
def login(
    payload: LoginRequest, response: Response, request: Request, db: Db, settings: AppSettings
) -> UserSummary:
    check_rate(request, "login", 10)
    user = authenticate(db, str(payload.email), payload.password)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token, csrf_token = start_session(db, user, settings)
    response.set_cookie(
        settings.auth_cookie_name,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    response.set_cookie(
        settings.csrf_cookie_name,
        csrf_token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="strict",
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    return UserSummary.model_validate(user)


@router.get("/me", response_model=UserSummary)
def me(auth: CurrentAuth) -> UserSummary:
    return UserSummary.model_validate(auth.user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, auth: CsrfAuth, db: Db, settings: AppSettings) -> None:
    revoke_session(db, auth.session, auth.user)
    response.delete_cookie(settings.auth_cookie_name, path="/")
    response.delete_cookie(settings.csrf_cookie_name, path="/")
