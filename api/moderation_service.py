
from api.moderation_store import moderation_store

# ==========================================
# CONFIGURACIÓN DE PENALIZACIONES
# ==========================================

PENALIZACIONES = {
    1: 0,
    2: 1,
    3: 5,
    4: 15,
    5: 30
}

LIMITE_ADVERTENCIAS_VULGARIDAD = 3


# ==========================================
# PROCESAR INFRACCIÓN
# ==========================================

def procesar_infraccion(session_id, conexion=None):
    """Registra una infracción y determina su consecuencia."""

    restriccion = moderation_store.obtener_restriccion(
        session_id,
        conexion=conexion
    )

    if restriccion is not None:
        return {
            "infracciones": moderation_store.obtener_infracciones(
                session_id,
                conexion=conexion
            ),
            "estado": "RESTRINGIDO",
            "fecha_fin": restriccion.isoformat(),
            "mensaje": (
                "Tu sesión tiene una restricción activa. "
                "No puedes continuar."
            )
        }

    total = moderation_store.registrar_infraccion(
        session_id,
        conexion=conexion
    )

    nivel = min(total, 5)
    minutos = PENALIZACIONES[nivel]

    if minutos == 0:
        return {
            "infracciones": total,
            "estado": "ADVERTENCIA",
            "mensaje": (
                "Esta es tu primera infracción. "
                "Recibes una advertencia formal."
            )
        }

    fecha_fin = moderation_store.aplicar_restriccion(
        session_id,
        minutos,
        conexion=conexion
    )

    return {
        "infracciones": total,
        "estado": "RESTRINGIDO",
        "duracion_minutos": minutos,
        "fecha_fin": fecha_fin.isoformat(),
        "mensaje": f"Has sido restringido durante {minutos} minutos."
    }


# ==========================================
# EVALUAR MODERACIÓN
# ==========================================

def evaluar_moderacion(
    session_id,
    resultado_modelo,
    confirmacion_humana=False,
    conexion=None
):
    """
    Evalúa la predicción y determina si corresponde
    permitir, advertir o sancionar.
    """

    categoria = resultado_modelo["categoria_predicha"]
    probabilidades = resultado_modelo["probabilidades"]
    margen = resultado_modelo["margen"]

    confianza = probabilidades[categoria]

    infracciones = moderation_store.obtener_infracciones(
        session_id,
        conexion=conexion
    )

    advertencias = moderation_store.obtener_advertencias_vulgaridad(
        session_id,
        conexion=conexion
    )

    UMBRAL_SANCION_OFENSIVA = 0.50

    # ==========================================
    # OFENSIVO HACIA PERSONA O GRUPO
    # ==========================================

    if categoria in ("OFP", "OFG"):

        if (
            confianza >= UMBRAL_SANCION_OFENSIVA
            or confirmacion_humana
        ):

            sancion = procesar_infraccion(
                session_id,
                conexion=conexion
            )

            return {
                **sancion,
                "categoria_predicha": categoria,
                "confianza": confianza,
                "margen": margen,
                "tipo_infraccion": "DIRECTA",
                "advertencias_vulgaridad": advertencias
            }

        return {
            "estado": "SIN_SANCION",
            "infracciones": infracciones,
            "categoria_predicha": categoria,
            "confianza": confianza,
            "margen": margen,
            "tipo_infraccion": None,
            "advertencias_vulgaridad": advertencias,
            "mensaje": (
                "El comentario fue identificado como potencialmente "
                "ofensivo, pero la probabilidad no alcanza el "
                "umbral mínimo del 50%. No se aplica una sanción."
            )
        }

    # ==========================================
    # VULGAR U OBSCENO
    # ==========================================

    if categoria == "NOE":

        total_advertencias = (
            moderation_store.registrar_advertencia_vulgaridad(
                session_id,
                conexion=conexion
            )
        )

        if total_advertencias >= LIMITE_ADVERTENCIAS_VULGARIDAD:

            moderation_store.reiniciar_advertencias_vulgaridad(
                session_id,
                conexion=conexion
            )

            sancion = procesar_infraccion(
                session_id,
                conexion=conexion
            )

            return {
                **sancion,
                "categoria_predicha": categoria,
                "confianza": confianza,
                "margen": margen,
                "tipo_infraccion": "POR_REINCIDENCIA",
                "advertencias_vulgaridad": 0,
                "advertencias_convertidas": total_advertencias,
                "mensaje_moderacion": (
                    "Has acumulado tres advertencias por "
                    "lenguaje vulgar. Se ha registrado una infracción."
                )
            }

        return {
            "estado": "ADVERTENCIA_VULGAR",
            "infracciones": infracciones,
            "categoria_predicha": categoria,
            "confianza": confianza,
            "margen": margen,
            "tipo_infraccion": None,
            "advertencias_vulgaridad": total_advertencias,
            "advertencias_restantes": (
                LIMITE_ADVERTENCIAS_VULGARIDAD
                - total_advertencias
            ),
            "mensaje": (
                "El comentario contiene lenguaje vulgar u obsceno. "
                f"Esta es tu advertencia {total_advertencias} "
                f"de {LIMITE_ADVERTENCIAS_VULGARIDAD}. "
                "Si acumulas tres advertencias, se registrará "
                "una infracción."
            )
        }

    # ==========================================
    # COMENTARIO NO OFENSIVO
    # ==========================================

    if categoria == "NO":

        return {
            "estado": "PERMITIDO",
            "infracciones": infracciones,
            "categoria_predicha": categoria,
            "confianza": confianza,
            "margen": margen,
            "tipo_infraccion": None,
            "advertencias_vulgaridad": advertencias,
            "mensaje": "El comentario ha sido permitido."
        }

    # ==========================================
    # CATEGORÍA NO RECONOCIDA
    # ==========================================

    return {
        "estado": "SIN_CLASIFICACION",
        "infracciones": infracciones,
        "categoria_predicha": categoria,
        "confianza": confianza,
        "margen": margen,
        "advertencias_vulgaridad": advertencias,
        "mensaje": (
            "No se reconoce la categoría del comentario. "
            "No se ha aplicado ninguna sanción."
        )
    }
