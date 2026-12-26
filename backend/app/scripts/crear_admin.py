from __future__ import annotations
import asyncio
import sys

from sqlalchemy import select
from passlib.context import CryptContext

from app.database import AsyncSessionLocal
from app.models.usuario import Usuario

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def crear_admin(
    correo: str,
    password: str,
    nombres: str,
    apellidos: str,
    cedula: str,
    registro: str | None = None,
) -> None:
    """Crea un usuario ARQUITECTO_SISTEMA. Uso programático."""
    async with AsyncSessionLocal() as db:
        existe = await db.execute(select(Usuario).where(Usuario.correo == correo))
        if existe.scalar_one_or_none():
            print(f"[WARN] El usuario {correo} ya existe.")
            return
        admin = Usuario(
            correo=correo,
            nombres=nombres,
            apellidos=apellidos,
            cedula=cedula,
            registro_medico=registro,
            password_hash=_pwd.hash(password),
            rol="ARQUITECTO_SISTEMA",
            activo=True,
        )
        db.add(admin)
        await db.commit()
        print(f"[OK] Administrador creado: {correo}")


async def main() -> None:
    if len(sys.argv) >= 6:
        correo, pwd, nombres, apellidos, cedula = sys.argv[1:6]
        registro = sys.argv[6] if len(sys.argv) > 6 else None
        await crear_admin(correo, pwd, nombres, apellidos, cedula, registro)
        return

    print("Crear usuario administrador HCE-MedPro")
    correo = input("Correo: ").strip().lower()
    pwd = input("Contraseña: ")
    await crear_admin(
        correo=correo,
        password=pwd,
        nombres=input("Nombres: ").strip(),
        apellidos=input("Apellidos: ").strip(),
        cedula=input("Cédula: ").strip(),
        registro=input("Registro médico (opcional): ").strip() or None,
    )


if __name__ == "__main__":
    asyncio.run(main())
