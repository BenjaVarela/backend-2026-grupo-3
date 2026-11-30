from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr

from app.domain.auth import PASSWORD_MAX, PASSWORD_MIN, Rol

Email = Annotated[EmailStr, Field(max_length=254, examples=["usuario@example.com"])]
Password = Annotated[
    SecretStr, Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX, examples=["clave-de-ejemplo-123"])
]


class Identificador(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email


class Registro(Identificador):
    password: Password


class Login(Identificador):
    password: Annotated[SecretStr, Field(min_length=1, max_length=PASSWORD_MAX, examples=["clave-de-ejemplo-123"])]


class Restablecimiento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: Annotated[SecretStr, Field(min_length=1, max_length=2048, examples=["<jwt-de-recuperacion>"])]
    nueva_password: Password


class UsuarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr = Field(examples=["usuario@example.com"])
    rol: Rol


class AccessResponse(BaseModel):
    access_token: str = Field(examples=["<jwt-de-acceso>"])
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(examples=[900])


class Mensaje(BaseModel):
    mensaje: str = Field(examples=["Si la cuenta puede recuperarse, recibirás un correo con las instrucciones."])
