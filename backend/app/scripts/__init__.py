from __future__ import annotations
import asyncio
from getpass import getpass

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.usuario import Usuario
from app.utils.security import hash_password


async def crear_admin() -> None:
    print("=" * 60)
    print("  HCE-MedPro — Creación de usuario administrador")
    print("=" * 60)

    correo = input("Correo: ").strip().lower()
    nombres = input("Nombres: ").strip()
    apellidos = input("Apellidos: ").strip()
    cedula = input("Cédula: ").strip()
    registro = input("Registro médico (opcional): ").strip() or None
    password = getpass("Contraseña (mín. 8 caracteres): ")
    password2 = getpass("Confirme contraseña: ")

    if password != password2:
        print("ERROR: Las contraseñas no coinciden.")
        return
    if len(password) < 8:
        print("ERROR: La contraseña debe tener al menos 8 caracteres.")
        return

    password_hash = hash_password(password)

    async with AsyncSessionLocal() as db:
        existe = await db.execute(select(Usuario).where(Usuario.correo == correo))
        if existe.scalar_one_or_none():
            print(f"ERROR: Ya existe un usuario con el correo {correo}.")
            return

        admin = Usuario(
            correo=correo,
            nombres=nombres,
            apellidos=apellidos,
            cedula=cedula,
            registro_medico=registro,
            password_hash=password_hash,
            rol="ARQUITECTO_SISTEMA",
            activo=True,
        )
        db.add(admin)
        await db.commit()
        print(f"\n[OK] Usuario administrador creado: {correo}")


if __name__ == "__main__":
    asyncio.run(crear_admin())
