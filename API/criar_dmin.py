from database import SessionLocal
from models import Usuarios
from auth import hash_password

db = SessionLocal()

admin = Usuarios(
    nome="Felipe Carreiro",
    email="felipe@admin.com",
    senha_hash=hash_password("felipe1234"),
    cargo="admin"
)

db.add(admin)
db.commit()
db.refresh(admin)

print(f"Admin criado com sucesso! id: {admin.id}, email: {admin.email}")

db.close()