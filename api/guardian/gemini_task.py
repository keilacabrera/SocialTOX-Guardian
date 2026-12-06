
import logging

from api.guardian.gemini_service import analizar_con_gemini
from api.guardian.review_store import guardar_analisis_gemini


logger = logging.getLogger(__name__)


def procesar_analisis_gemini(
    revision_id,
    comentario,
    resultado_modelo,
    decision_guardian
):
    """
    Ejecuta el análisis complementario de Gemini
    y almacena el resultado sin resolver la revisión humana.
    """

    try:
        analisis = analizar_con_gemini(
            comentario=comentario,
            resultado_modelo=resultado_modelo,
            decision_guardian=decision_guardian
        )

        guardar_analisis_gemini(
            revision_id=revision_id,
            analisis=analisis
        )

    except Exception as error:

        logger.exception(
            "Error al analizar la revisión %s con Gemini",
            revision_id
        )

        try:
            guardar_analisis_gemini(
                revision_id=revision_id,
                error=str(error)
            )

        except Exception:
            logger.exception(
                "No se pudo almacenar el error de Gemini "
                "para la revisión %s",
                revision_id
            )
