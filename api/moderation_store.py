
import sqlite3

from datetime import datetime, timedelta, timezone
from pathlib import Path


# ==========================================
# CONFIGURACIÓN DE SQLITE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "guardian_reviews.db"


def obtener_conexion():
    """Abre una conexión con la base de datos SQLite."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    return sqlite3.connect(DB_PATH)


def inicializar_base_datos():
    """Crea la tabla de estado de moderación si no existe."""

    conexion = obtener_conexion()

    try:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS estado_moderacion (
                session_id TEXT PRIMARY KEY,
                infracciones INTEGER NOT NULL DEFAULT 0,
                advertencias_vulgaridad INTEGER NOT NULL DEFAULT 0,
                restriccion_hasta TEXT
            )
        """)

        conexion.commit()

    finally:
        conexion.close()

def reiniciar_estado_moderacion():
    """
    Reinicia los contadores y restricciones al iniciar
    una nueva ejecución del backend.
    """

    conexion = obtener_conexion()

    try:
        conexion.execute("""
            UPDATE estado_moderacion
            SET
                infracciones = 0,
                advertencias_vulgaridad = 0,
                restriccion_hasta = NULL
        """)

        conexion.commit()

    finally:
        conexion.close()

# ==========================================
# ALMACENAMIENTO DE MODERACIÓN
# ==========================================

class ModerationStore:

    # ==========================================
    # GESTIÓN DE INFRACCIONES
    # ==========================================

    def registrar_infraccion(self, session_id, conexion=None):
        """Registra una infracción confirmada para una sesión."""

        propia = conexion is None
        conexion = conexion or obtener_conexion()

        try:
            conexion.execute("""
                INSERT INTO estado_moderacion (
                    session_id,
                    infracciones
                )
                VALUES (?, 1)

                ON CONFLICT(session_id)
                DO UPDATE SET
                    infracciones = infracciones + 1
            """, (session_id,))

            if propia:
                conexion.commit()

            fila = conexion.execute("""
                SELECT infracciones
                FROM estado_moderacion
                WHERE session_id = ?
            """, (session_id,)).fetchone()

            return fila[0]

        finally:
            if propia:
                conexion.close()

    def obtener_infracciones(self, session_id, conexion=None):
        """Devuelve la cantidad de infracciones de una sesión."""

        propia = conexion is None
        conexion = conexion or obtener_conexion()

        try:
            fila = conexion.execute("""
                SELECT infracciones
                FROM estado_moderacion
                WHERE session_id = ?
            """, (session_id,)).fetchone()

            return fila[0] if fila else 0

        finally:
            if propia:
                conexion.close()

    # ==========================================
    # GESTIÓN DE ADVERTENCIAS POR VULGARIDAD
    # ==========================================

    def registrar_advertencia_vulgaridad(
        self, session_id, conexion=None
    ):
        """Registra una advertencia por lenguaje vulgar."""

        propia = conexion is None
        conexion = conexion or obtener_conexion()

        try:
            conexion.execute("""
                INSERT INTO estado_moderacion (
                    session_id,
                    advertencias_vulgaridad
                )
                VALUES (?, 1)

                ON CONFLICT(session_id)
                DO UPDATE SET
                    advertencias_vulgaridad =
                        advertencias_vulgaridad + 1
            """, (session_id,))

            if propia:
                conexion.commit()

            fila = conexion.execute("""
                SELECT advertencias_vulgaridad
                FROM estado_moderacion
                WHERE session_id = ?
            """, (session_id,)).fetchone()

            return fila[0]

        finally:
            if propia:
                conexion.close()

    def obtener_advertencias_vulgaridad(
        self, session_id, conexion=None
    ):
        """Devuelve las advertencias acumuladas por vulgaridad."""

        propia = conexion is None
        conexion = conexion or obtener_conexion()

        try:
            fila = conexion.execute("""
                SELECT advertencias_vulgaridad
                FROM estado_moderacion
                WHERE session_id = ?
            """, (session_id,)).fetchone()

            return fila[0] if fila else 0

        finally:
            if propia:
                conexion.close()

    def reiniciar_advertencias_vulgaridad(
        self, session_id, conexion=None
    ):
        """Reinicia el contador de advertencias por vulgaridad."""

        propia = conexion is None
        conexion = conexion or obtener_conexion()

        try:
            conexion.execute("""
                INSERT INTO estado_moderacion (
                    session_id,
                    advertencias_vulgaridad
                )
                VALUES (?, 0)

                ON CONFLICT(session_id)
                DO UPDATE SET
                    advertencias_vulgaridad = 0
            """, (session_id,))

            if propia:
                conexion.commit()

        finally:
            if propia:
                conexion.close()

    # ==========================================
    # GESTIÓN DE RESTRICCIONES
    # ==========================================

    def aplicar_restriccion(
        self, session_id, minutos, conexion=None
    ):
        """Establece una restricción temporal."""

        fecha_fin = datetime.now(timezone.utc) + timedelta(
            minutes=minutos
        )

        propia = conexion is None
        conexion = conexion or obtener_conexion()

        try:
            conexion.execute("""
                INSERT INTO estado_moderacion (
                    session_id,
                    restriccion_hasta
                )
                VALUES (?, ?)

                ON CONFLICT(session_id)
                DO UPDATE SET
                    restriccion_hasta = excluded.restriccion_hasta
            """, (
                session_id,
                fecha_fin.isoformat()
            ))

            if propia:
                conexion.commit()

            return fecha_fin

        finally:
            if propia:
                conexion.close()

    def obtener_restriccion(self, session_id, conexion=None):
        """Devuelve la restricción activa, si existe."""

        propia = conexion is None
        conexion = conexion or obtener_conexion()

        try:
            fila = conexion.execute("""
                SELECT restriccion_hasta
                FROM estado_moderacion
                WHERE session_id = ?
            """, (session_id,)).fetchone()

            if fila is None or fila[0] is None:
                return None

            fecha_fin = datetime.fromisoformat(fila[0])

            if datetime.now(timezone.utc) >= fecha_fin:

                conexion.execute("""
                    UPDATE estado_moderacion
                    SET restriccion_hasta = NULL
                    WHERE session_id = ?
                """, (session_id,))

                if propia:
                    conexion.commit()

                return None

            return fecha_fin

        finally:
            if propia:
                conexion.close()


# ==========================================
# INSTANCIA COMPARTIDA
# ==========================================

inicializar_base_datos()

moderation_store = ModerationStore()
