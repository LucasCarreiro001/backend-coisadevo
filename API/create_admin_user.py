#!/usr/bin/env python3
"""
Script to create the admin user in the database.
Run this once to set up the initial admin user.

Usage:
    python create_admin_user.py
"""

import os
from sqlalchemy.orm import Session
from database import SessionLocal, engine
from models import Usuarios
from auth import hash_password

def create_admin_user():
    """Create the initial admin user"""
    db = SessionLocal()
    try:
        # Check if user already exists
        existing_user = db.query(Usuarios).filter(
            Usuarios.email == "lucas@coisadevo.com"
        ).first()
        
        if existing_user:
            print("✗ User 'lucas@coisadevo.com' already exists!")
            return False
        
        # Create new admin user
        novo_usuario = Usuarios(
            nome="Lucas Carreiro",
            email="lucas@coisadevo.com",
            senha_hash=hash_password("lucas2112"),
            cargo="admin"
        )
        
        db.add(novo_usuario)
        db.commit()
        db.refresh(novo_usuario)
        
        print("✓ Admin user created successfully!")
        print(f"\n  ID: {novo_usuario.id}")
        print(f"  Nome: {novo_usuario.nome}")
        print(f"  Email: {novo_usuario.email}")
        print(f"  Cargo: {novo_usuario.cargo}")
        print(f"\n✓ Login credentials:")
        print(f"  Email: lucas@coisadevo.com")
        print(f"  Password: lucas2112")
        
        return True
        
    except Exception as e:
        print(f"✗ Error creating user: {e}")
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    create_admin_user()

