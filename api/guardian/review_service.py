
import json
import sqlite3

from api.guardian.review_store import (
    obtener_conexion,
    reservar_revision,
    resolver_revision,
    CATEGORIAS_VALIDAS,
)

from api.moderation_service import evaluar_moderacion


class RevisionNoEncontrada(Exception):
    """La revisión solicitada no existe."""


class RevisionNoDisponible(Exception):
    """La revisión ya fue procesada o no está pendiente."""


def resolver_revision_atomica(
    revision_id,
    categoria_final,
    observaciones=None
):
    """
    Resuelve una revisión humana y aplica la moderación
    dentro de una única transacción SQLite.
    """

    if categoria_final not in CATEGORIAS_VALIDAS:
        raise ValueError("La categoría indicada no es válida.")

    conexion = obtener_conexion()
    conexion.row_factory = sqlite3.Row

    try:
        # Inicia una transacción de escritura.
        # Evita que dos solicitudes resuelvan la misma revisión.
        conexion.execute("BEGIN IMMEDIATE")

        # 1. Comprobar que la revisión existe.
        fila = conexion.execute("""
            SELECT *
            FROM revisiones
            WHERE id = ?
        """, (revision_id,)).fetchone()

        if fila is None:
            raise RevisionNoEncontrada(
                "No se encontró la revisión solicitada."
            )

        if fila["estado"] != "PENDIENTE":
            raise RevisionNoDisponible(
                "La revisión ya está siendo procesada o fue resuelta."
            )

        revision = dict(fila)
        revision["probabilidades"] = json.loads(
            revision["probabilidades"]
        )

        # 2. Reservar la revisión dentro de la transacción.
        reservada = reservar_revision(
            revision_id,
            conexion=conexion
        )

        if not reservada:
            raise RevisionNoDisponible(
                "No fue posible reservar la revisión."
            )

        # 3. Preparar la clasificación confirmada por la persona.
        resultado_humano = {
            "comentario": revision["comentario"],
            "categoria_predicha": categoria_final,
            "probabilidades": revision["probabilidades"],
            "margen": revision["margen"]
        }

        # 4. Aplicar las reglas de moderación existentes.
        # Todas las operaciones utilizan la misma conexión.
        resultado_moderacion = evaluar_moderacion(
            revision["session_id"],
            resultado_humano,
            confirmacion_humana=True,
            conexion=conexion
        )

        resultado_moderacion["origen_decision"] = (
            "REVISION_HUMANA"
        )

        # 5. Marcar la revisión como resuelta.
        actualizada = resolver_revision(
            revision_id,
            categoria_final,
            observaciones,
            conexion=conexion
        )

        if not actualizada:
            raise RuntimeError(
                "No se pudo finalizar el registro de la revisión."
            )

        # 6. Confirmar todos los cambios juntos.
        conexion.commit()

        return {
            "revision_id": revision_id,
            "estado": "RESUELTA",
            "categoria_original": revision["categoria_predicha"],
            "categoria_final": categoria_final,
            "origen_decision": "REVISION_HUMANA",
            "moderacion": resultado_moderacion
        }

    except Exception:
        # Si algo falla, deshacer todos los cambios.
        conexion.rollback()
        raise

    finally:
        conexion.close()
