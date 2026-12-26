import asyncio
import bcrypt
from sqlalchemy import select
from app.database import AsyncSessionLocal
from app.models.usuario import Usuario

async def go():
    async with AsyncSessionLocal() as db:
        e = await db.execute(select(Usuario).where(Usuario.correo == 'admin@hcemedpro.com'))
        if not e.scalar_one_or_none():
            u = Usuario(
                correo='admin@hcemedpro.com',
                nombres='Admin',
                apellidos='HCE',
                cedula='12345678',
                registro_medico='RM-001',
                password_hash=bcrypt.hashpw(b'Admin123!', bcrypt.gensalt(12)).decode(),
                rol='ARQUITECTO_SISTEMA',
                activo=True
            )
            db.add(u)
            await db.commit()
            print("OK - Admin user created successfully")
        else:
            print("INFO - Admin user already exists")

if __name__ == "__main__":
    asyncio.run(go())
