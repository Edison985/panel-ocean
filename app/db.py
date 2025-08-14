from sqlalchemy import create_engine, text
import pandas as pd
import os
import bcrypt
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

# Crear conexión global
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# ===== Funciones de conexión y consulta =====
def get_estado_sync():
    with engine.connect() as conn:
        result = conn.execute(text(
            "SELECT sync_active, last_synced_id FROM estado_sync ORDER BY id DESC LIMIT 1"
        ))
        row = result.fetchone()
        if row:
            return bool(row[0]), row[1]
        return True, None

def update_estado_sync(sync_active, last_synced_id):
    if last_synced_id is not None:
        last_synced_id = int(last_synced_id)
    with engine.begin() as conn:  # begin() => commit automático
        conn.execute(
            text("""
                UPDATE estado_sync
                SET sync_active = :active,
                    last_synced_id = :last_id,
                    last_update = NOW()
                WHERE id = 1
            """),
            {"active": sync_active, "last_id": last_synced_id}
        )

def verificar_usuario(usuario, password):
    """Verifica usuario y contraseña y devuelve rol si es correcto"""
    with engine.connect() as conn:
        result = conn.execute(
            text("SELECT usuario_clave, usuario_idrol FROM usuario WHERE usuario_nombre = :u"),
            {"u": usuario}
        ).fetchone()

        if result:
            hashed_password = result[0].encode('utf-8')
            rol = result[1]
            if bcrypt.checkpw(password.encode('utf-8'), hashed_password):
                return rol  #Rol
        return None  # Contraseña incorrecta o usuario no encontrado

def run_query(query, params=None):
    """Consulta genérica, retorna DataFrame."""
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn, params=params)
