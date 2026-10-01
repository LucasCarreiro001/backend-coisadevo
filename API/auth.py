import os
from datetime import datetime, timedelta
import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

OAuth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

SECRET_KEY = os.getenv("SECRET_KEY", "Fbue1cahV/B68ZiCgJl4cxw1DWtq9np/mrbXxCA13MY=")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 2160


def criar_token(dados: dict):
    to_encode = dados.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def verificar_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


# Criptografia de senhas usando o pacote nativo 'bcrypt'
def hash_password(password: str) -> str:
    # Converte a senha para bytes e gera o hash
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(pwd_bytes, salt)
    return hashed.decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    # Compara a senha digitada com o hash salvo no banco
    pwd_bytes = password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(pwd_bytes, hashed_bytes)


def usuario_atual(token: str = Depends(OAuth2_scheme)):
    payload = verificar_token(token)
    if payload is None:
        raise HTTPException(
            status_code=401, detail="Token inválido ou expirado"
        )
    return payload


def exigir_cargo_admin(usuario: dict = Depends(usuario_atual)):
    if usuario.get("cargo") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Acesso permitido somente a administradores",
        )
    return usuario
