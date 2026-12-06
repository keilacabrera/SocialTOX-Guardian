
import json
import sqlite3

from datetime import datetime, timezone
from pathlib import Path


# ==========================================
# CONFIGURACIÓN DE SQLITE
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "guardian_reviews.db"


CATEGORIAS_VALIDAS = {"NO", "NOE", "OFP", "OFG"}


def obtener_conexion():
    """Abre una conexión con la base de datos SQLite."""

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    return sqlite3.connect(DB_PATH)


def inicializar_base_datos():
    """Crea la tabla de revisiones si todavía no existe."""

    conexion = obtener_conexion()

    try:
        conexion.execute("""
            CREATE TABLE IF NOT EXISTS revisiones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT,
                comentario TEXT NOT NULL,
                categoria_predicha TEXT NOT NULL,
                probabilidades TEXT NOT NULL,
                confianza REAL NOT NULL,
                margen REAL NOT NULL,
                motivo TEXT,
                estado TEXT NOT NULL DEFAULT 'PENDIENTE',
                categoria_final TEXT,
                observaciones TEXT,
                fecha_creacion TEXT NOT NULL,
                fecha_revision TEXT
            )
        """)

                # ==========================================
        # MIGRACIÓN: CAMPOS PARA GEMINI
        # ==========================================

        columnas = {
            fila[1]
            for fila in conexion.execute(
                "PRAGMA table_info(revisiones)"
            ).fetchall()
        }

        if "analisis_gemini" not in columnas:
            conexion.execute("""
                ALTER TABLE revisiones
                ADD COLUMN analisis_gemini TEXT
            """)

        if "estado_analisis_gemini" not in columnas:
            conexion.execute("""
                ALTER TABLE revisiones
                ADD COLUMN estado_analisis_gemini TEXT
                NOT NULL DEFAULT 'PENDIENTE'
            """)

        if "fecha_analisis_gemini" not in columnas:
            conexion.execute("""
                ALTER TABLE revisiones
                ADD COLUMN fecha_analisis_gemini TEXT
            """)

        conexion.commit()

    finally:
        conexion.close()


# ==========================================
# GUARDAR REVISIÓN
# ==========================================

def guardar_revision(
    resultado_modelo,
    decision_guardian,
    session_id=None
):
    """Guarda una predicción que necesita revisión humana."""

    if not decision_guardian.get("requiere_revision"):
        raise ValueError(
            "Esta predicción no requiere revisión humana."
        )

    conexion = obtener_conexion()

    try:
        fecha = datetime.now(timezone.utc).isoformat()

        cursor = conexion.execute("""
            INSERT INTO revisiones (
                session_id,
                comentario,
                categoria_predicha,
                probabilidades,
                confianza,
                margen,
                motivo,
                fecha_creacion
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session_id,
            resultado_modelo["comentario"],
            decision_guardian["categoria_predicha"],
            json.dumps(resultado_modelo["probabilidades"]),
            decision_guardian["confianza"],
            decision_guardian["margen"],
            decision_guardian["motivo"],
            fecha
        ))

        conexion.commit()

        return cursor.lastrowid

    finally:
        conexion.close()


# ==========================================
# GUARDAR ANÁLISIS DE GEMINI
# ==========================================

def guardar_analisis_gemini(
    revision_id,
    analisis=None,
    error=None
):
    """
    Guarda el análisis complementario de Gemini
    sin modificar el estado de la revisión humana.
    """

    if analisis is None and error is None:
        raise ValueError(
            "Debe proporcionarse un análisis o un error."
        )

    fecha = datetime.now(timezone.utc).isoformat()

    if error is not None:
        contenido = json.dumps({
            "error": str(error)
        }, ensure_ascii=False)

        estado = "ERROR"

    else:
        contenido = json.dumps(
            analisis,
            ensure_ascii=False
        )

        estado = "COMPLETADO"

    conexion = obtener_conexion()

    try:
        cursor = conexion.execute("""
            UPDATE revisiones
            SET analisis_gemini = ?,
                estado_analisis_gemini = ?,
                fecha_analisis_gemini = ?
            WHERE id = ?
        """, (
            contenido,
            estado,
            fecha,
            revision_id
        ))

        if cursor.rowcount == 0:
            raise ValueError(
                "No se encontró la revisión indicada."
            )

        conexion.commit()

        return {
            "revision_id": revision_id,
            "estado_analisis_gemini": estado,
            "fecha_analisis_gemini": fecha
        }

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ==========================================
# LISTAR REVISIONES
# ==========================================

def listar_revisiones_pendientes():
    """Devuelve todas las revisiones pendientes."""

    conexion = obtener_conexion()
    conexion.row_factory = sqlite3.Row

    try:
        filas = conexion.execute("""
            SELECT *
            FROM revisiones
            WHERE estado = 'PENDIENTE'
            ORDER BY fecha_creacion ASC
        """).fetchall()

        
        revisiones = []

        for fila in filas:
            revision = dict(fila)

            # Convertir probabilidades a objeto JSON.
            revision["probabilidades"] = json.loads(
                revision["probabilidades"]
            )

            # Convertir el análisis Gemini a objeto JSON.
            contenido_gemini = revision["analisis_gemini"]

            if contenido_gemini:
                try:
                    revision["analisis_gemini"] = json.loads(
                        contenido_gemini
                    )

                except json.JSONDecodeError:
                    revision["analisis_gemini"] = {
                        "error": (
                            "El análisis almacenado "
                            "no tiene un formato JSON válido."
                        )
                    }
            else:
                revision["analisis_gemini"] = None

            revisiones.append(revision)

        return revisiones

    finally:
        conexion.close()



# ==========================================
# HISTORIAL ADMINISTRATIVO
# ==========================================

def listar_revisiones_historial(estado=None):
    """
    Devuelve el historial de revisiones.

    Permite consultar todas las revisiones o filtrarlas
    por estado.
    """

    estados_validos = {
        "PENDIENTE",
        "EN_PROCESO",
        "RESUELTA"
    }

    conexion = obtener_conexion()
    conexion.row_factory = sqlite3.Row

    try:
        consulta = """
            SELECT *
            FROM revisiones
        """

        parametros = ()

        if estado is not None:
            estado = estado.upper()

            if estado not in estados_validos:
                raise ValueError(
                    "El estado indicado no es válido."
                )

            consulta += """
                WHERE estado = ?
            """

            parametros = (estado,)

        consulta += """
            ORDER BY fecha_creacion DESC
        """

        filas = conexion.execute(
            consulta,
            parametros
        ).fetchall()

        revisiones = []

        for fila in filas:
            revision = dict(fila)

            revision["probabilidades"] = json.loads(
                revision["probabilidades"]
            )

            revisiones.append(revision)

        return revisiones

    finally:
        conexion.close()


# ==========================================
# OBTENER REVISIÓN PENDIENTE
# ==========================================

def obtener_revision_pendiente(
    revision_id,
    conexion=None
):
    """Busca una revisión pendiente por su identificador."""

    propia = conexion is None
    conexion = conexion or obtener_conexion()
    conexion.row_factory = sqlite3.Row

    try:
        fila = conexion.execute("""
            SELECT *
            FROM revisiones
            WHERE id = ?
              AND estado = 'PENDIENTE'
        """, (revision_id,)).fetchone()

        if fila is None:
            return None

        revision = dict(fila)

        revision["probabilidades"] = json.loads(
            revision["probabilidades"]
        )

        return revision

    finally:
        if propia:
            conexion.close()


# ==========================================
# RESERVAR REVISIÓN
# ==========================================

def reservar_revision(
    revision_id,
    conexion=None
):
    """Reserva una revisión pendiente."""

    propia = conexion is None
    conexion = conexion or obtener_conexion()

    try:
        cursor = conexion.execute("""
            UPDATE revisiones
            SET estado = 'EN_PROCESO'
            WHERE id = ?
              AND estado = 'PENDIENTE'
        """, (revision_id,))

        if propia:
            conexion.commit()

        return cursor.rowcount > 0

    finally:
        if propia:
            conexion.close()


# ==========================================
# RECUPERAR REVISIÓN INTERRUMPIDA
# ==========================================

def recuperar_revision_interrumpida(revision_id):
    """
    Devuelve una revisión EN_PROCESO a PENDIENTE
    para que pueda ser revisada nuevamente.

    No ejecuta moderación ni modifica las sanciones.
    """

    conexion = obtener_conexion()

    try:
        cursor = conexion.execute("""
            UPDATE revisiones
            SET estado = 'PENDIENTE'
            WHERE id = ?
              AND estado = 'EN_PROCESO'
        """, (revision_id,))

        conexion.commit()

        return cursor.rowcount > 0

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()

# ==========================================
# RESOLVER REVISIÓN
# ==========================================

def resolver_revision(
    revision_id,
    categoria_final,
    observaciones=None,
    conexion=None
):
    """Finaliza una revisión reservada."""

    if categoria_final not in CATEGORIAS_VALIDAS:
        raise ValueError(
            "La categoría indicada no es válida."
        )

    propia = conexion is None
    conexion = conexion or obtener_conexion()

    try:
        fecha = datetime.now(timezone.utc).isoformat()

        cursor = conexion.execute("""
            UPDATE revisiones
            SET estado = 'RESUELTA',
                categoria_final = ?,
                observaciones = ?,
                fecha_revision = ?
            WHERE id = ?
              AND estado = 'EN_PROCESO'
        """, (
            categoria_final,
            observaciones,
            fecha,
            revision_id
        ))

        if propia:
            conexion.commit()

        return cursor.rowcount > 0

    finally:
        if propia:
            conexion.close()


# ==========================================
# INICIALIZACIÓN
# ==========================================

inicializar_base_datos()
