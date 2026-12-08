import os
import json

from uuid import uuid4
from pathlib import Path
from time import perf_counter
from typing import Literal
from datetime import datetime, timezone
from contextlib import asynccontextmanager
# from fastapi import FastAPI

# from fastapi import FastAPI, HTTPException, Request
from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    BackgroundTasks
)
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel, Field

from src.models.offendes_moderacion import analizar_comentario
from api.moderation_service import evaluar_moderacion
from api.estadisticas_store import estadisticas_store
from api.moderation_store import (
    moderation_store,
    reiniciar_estado_moderacion
)

from api.guardian.agent import guardian
from api.guardian.chat_service import (
    responder_chat_guardian,
    GeminiChatUnavailable,
)

from api.guardian.review_store import (
    guardar_revision,
    listar_revisiones_pendientes,
)

from api.guardian.review_service import (
    resolver_revision_atomica,
    RevisionNoEncontrada,
    RevisionNoDisponible,
)
from api.guardian.gemini_task import (
    procesar_analisis_gemini
)

# ==========================================
# CONFIGURACIÓN DE RUTAS DEL PROYECTO
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

RUTA_METRICAS = BASE_DIR / "resultados" / "resultados_modelos.json"

# ==========================================
# CONFIGURACIÓN PRINCIPAL
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el estado de moderación al iniciar el backend."""

    reiniciar_estado_moderacion()
    print("Estado de moderación reiniciado correctamente.")

    yield

app = FastAPI(
    title="SocialTOX API",
    description="API para detección y moderación de lenguaje ofensivo",
    version="1.0.0",
    lifespan=lifespan
)

# ==========================================
# CONFIGURACIÓN CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================================
# CONFIGURACIÓN DE SESIONES
# ==========================================

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv(
        "SOCIALTOX_SESSION_SECRET",
        "clave-temporal-solo-para-desarrollo"
    ),
    same_site="lax",
    https_only=False
)


# ==========================================
# MODELO DE DATOS
# ==========================================

class SolicitudAnalisis(BaseModel):
    comentario: str = Field(
        min_length=1,
        description="Comentario que se desea analizar"
    )

class SolicitudResolucionRevision(BaseModel):
    categoria_final: Literal["NO", "NOE", "OFP", "OFG"] = Field(
        ...,
        description="Categoría confirmada por el administrador."
    )
    observaciones: str | None = None    

class SolicitudChatGuardian(BaseModel):
    mensaje: str = Field(
        min_length=1,
        max_length=2000,
        description="Consulta dirigida a SocialTOX Guardian"
    )
    contexto: dict | None = None

# ==========================================
# FUNCIÓN AUXILIAR PARA SESIONES
# ==========================================

def obtener_session_id(request: Request):

    if "session_id" not in request.session:
        request.session["session_id"] = str(uuid4())

    return request.session["session_id"]


# ==========================================
# RUTA PRINCIPAL
# ==========================================

@app.get("/")
def inicio():
    return {
        "mensaje": "Bienvenido a SocialTOX API",
        "estado": "servidor funcionando"
    }


# ==========================================
# ESTADO DEL SERVIDOR
# ==========================================

@app.get("/api/salud")
def comprobar_salud():
    return {
        "estado": "correcto",
        "servicio": "SocialTOX Backend"
    }

# ==========================================
# OBTENER ESTADO DE SESIÓN
# ==========================================

@app.get("/api/sesion")
def obtener_sesion(request: Request):
    session_id = obtener_session_id(request)

    infracciones = moderation_store.obtener_infracciones(session_id)

    advertencias_vulgaridad = (
        moderation_store.obtener_advertencias_vulgaridad(session_id)
    )

    restriccion = moderation_store.obtener_restriccion(session_id)

    if restriccion is not None:
        tiempo_restante = max(
            0,
            int(
                (
                    restriccion - datetime.now(timezone.utc)
                ).total_seconds()
            )
        )

        if tiempo_restante > 0:
            return {
                "estado": "RESTRINGIDO",
                "infracciones": infracciones,
                "advertencias_vulgaridad": advertencias_vulgaridad,
                "tiempo_restante_segundos": tiempo_restante,
                "fecha_fin": restriccion.isoformat()
            }

    return {
        "estado": "ACTIVO",
        "infracciones": infracciones,
        "advertencias_vulgaridad": advertencias_vulgaridad,
        "tiempo_restante_segundos": 0
    }



# ==========================================
# ANALIZAR COMENTARIO Y MODERAR
# ==========================================

@app.post("/api/analizar")
def analizar(
    solicitud: SolicitudAnalisis,
    request: Request,
    background_tasks: BackgroundTasks
):

    comentario = solicitud.comentario.strip()

    # Validar que el comentario no esté vacío.
    if not comentario:
        raise HTTPException(
            status_code=400,
            detail="El comentario no puede estar vacío."
        )

    # Obtener la sesión del usuario.
    session_id = obtener_session_id(request)

    # Comprobar si existe una restricción.
    restriccion = moderation_store.obtener_restriccion(
        session_id
    )

    if restriccion is not None:

        tiempo_restante = max(
            0,
            int(
                (
                    restriccion - datetime.now(timezone.utc)
                ).total_seconds()
            )
        )

        if tiempo_restante > 0:
            raise HTTPException(
                status_code=429,
                detail={
                    "estado": "RESTRINGIDO",
                    "tiempo_restante_segundos": tiempo_restante,
                    "fecha_fin": restriccion.isoformat(),
                    "mensaje": "Tienes una restricción activa."
                }
            )

    # ==========================================
    # INICIAR CRONÓMETRO
    # ==========================================

    inicio_analisis = perf_counter()

    # ==========================================
    # ANALIZAR COMENTARIO MEDIANTE SOCIALTOX
    # ==========================================

    try:
        resultado_modelo = analizar_comentario(
            comentario
        )

    except Exception as error:
        print(f"Error en el servicio de predicción: {error}")

        raise HTTPException(
            status_code=503,
            detail=(
                "El servicio de predicción no está disponible "
                "en este momento. Inténtalo nuevamente más tarde."
            )
        ) from error

    # ==========================================
    # EVALUAR PREDICCIÓN MEDIANTE GUARDIAN
    # ==========================================

    try:
        decision_guardian = guardian.evaluar_prediccion(
            resultado_modelo
        )

    except ValueError as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "No se pudo validar la predicción generada "
                "por el modelo. El análisis fue interrumpido."
            )
        ) from error

    # ==========================================
    # DETERMINAR EL TIPO DE MODERACIÓN
    # ==========================================

    if decision_guardian["requiere_revision"]:

        # Guardar el comentario para revisión humana.
        revision_id = guardar_revision(
            resultado_modelo,
            decision_guardian,
            session_id=session_id
        )

        # Programar el análisis complementario de Gemini.
        background_tasks.add_task(
            procesar_analisis_gemini,
            revision_id=revision_id,
            comentario=comentario,
            resultado_modelo=resultado_modelo,
            decision_guardian=decision_guardian
        )

        # No aplicar sanciones mientras espera
        # la decisión del administrador.
        resultado_moderacion = {
            "estado": "REVISION_PENDIENTE",
            "mensaje": (
                "El comentario requiere una revisión "
                "por parte de un administrador."
            ),
            "revision_id": revision_id
        }

    else:

        # Si la predicción es confiable,
        # continuar con la moderación habitual.
        resultado_moderacion = evaluar_moderacion(
            session_id,
            resultado_modelo
        )

    # ==========================================
    # REGISTRAR ESTADÍSTICAS EN VIVO
    # ==========================================

    latencia_ms = (perf_counter() - inicio_analisis) * 1000

    estadisticas_store.registrar_analisis(
        resultado_modelo,
        resultado_moderacion,
        latencia_ms
    )

    # ==========================================
    # DEVOLVER RESULTADOS
    # ==========================================

    return {
        **resultado_modelo,
        "guardian": decision_guardian,
        "moderacion": resultado_moderacion
    }



@app.get("/api/metricas")
def obtener_metricas():

    if not RUTA_METRICAS.is_file():
        raise HTTPException(
            status_code=404,
            detail="No se encontró resultados_modelos.json"
        )

    try:
        with RUTA_METRICAS.open(
            "r", encoding="utf-8"
        ) as archivo:
            return json.load(archivo)

    except (OSError, json.JSONDecodeError):
        raise HTTPException(
            status_code=500,
            detail="No se pudieron leer las métricas"
        )

# ==========================================
# ESTADÍSTICAS EN VIVO
# ==========================================

@app.get("/api/estadisticas")
def obtener_estadisticas():
    return estadisticas_store.obtener_resumen()


# ==========================================
# GUARDIAN: LISTAR REVISIONES PENDIENTES
# ==========================================

@app.get("/api/guardian/revisiones")
def obtener_revisiones_pendientes():

    revisiones = listar_revisiones_pendientes()

    return {
        "total": len(revisiones),
        "revisiones": revisiones
    }

# ==========================================
# GUARDIAN: RESOLVER REVISIÓN HUMANA
# ==========================================

@app.post("/api/guardian/revisiones/{revision_id}/resolver")
def resolver_revision_humana(
    revision_id: int,
    solicitud: SolicitudResolucionRevision
):
    try:
        resultado = resolver_revision_atomica(
            revision_id=revision_id,
            categoria_final=solicitud.categoria_final,
            observaciones=solicitud.observaciones
        )

        return resultado

    except RevisionNoEncontrada as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except RevisionNoDisponible as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

# ==========================================
# GUARDIAN: CHAT INFORMATIVO
# ==========================================

@app.post("/api/guardian/chat")
def consultar_chat_guardian(solicitud: SolicitudChatGuardian):

    try:
        resultado = responder_chat_guardian(
            mensaje=solicitud.mensaje,
            contexto=solicitud.contexto
        )

        return resultado

    except GeminiChatUnavailable as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
       )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:
        print(f"Error en chat Guardian: {error}")

        raise HTTPException(
            status_code=503,
            detail=(
                "SocialTOX Guardian no puede responder en este momento. "
                "Inténtalo nuevamente más tarde."
            )
        )
