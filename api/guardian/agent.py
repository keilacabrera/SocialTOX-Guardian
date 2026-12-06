
import math


class SocialTOXGuardian:
    """
    Agente encargado de evaluar la incertidumbre de las
    predicciones de SocialTOX y solicitar revisión humana
    cuando sea necesario.
    """

    CATEGORIAS_VALIDAS = {"NO", "NOE", "OFP", "OFG"}

    def __init__(
        self,
        umbral_confianza=0.60,
        umbral_margen=0.15
    ):
        self.umbral_confianza = umbral_confianza
        self.umbral_margen = umbral_margen

    def validar_prediccion(self, resultado_modelo):
        """
        Comprueba que la predicción del modelo tenga
        una estructura y valores válidos.
        """

        if not isinstance(resultado_modelo, dict):
            raise ValueError(
                "El resultado del modelo debe ser un diccionario."
            )

        categoria = resultado_modelo.get("categoria_predicha")

        if categoria not in self.CATEGORIAS_VALIDAS:
            raise ValueError(
                f"Categoría inválida recibida: {categoria}"
            )

        probabilidades = resultado_modelo.get("probabilidades")

        if not isinstance(probabilidades, dict):
            raise ValueError(
                "Las probabilidades deben ser un diccionario."
            )

        if set(probabilidades.keys()) != self.CATEGORIAS_VALIDAS:
            raise ValueError(
                "La predicción debe incluir las probabilidades "
                "de NO, NOE, OFP y OFG."
            )

        for categoria_prob, valor in probabilidades.items():

            if (
                isinstance(valor, bool)
                or not isinstance(valor, (int, float))
                or not math.isfinite(valor)
                or not 0 <= valor <= 1
            ):
                raise ValueError(
                    f"Probabilidad inválida para {categoria_prob}."
                )

        suma_probabilidades = sum(probabilidades.values())

        if not math.isclose(
            suma_probabilidades,
            1.0,
            rel_tol=0.0,
            abs_tol=0.001
        ):
            raise ValueError(
                "La suma de las probabilidades debe ser aproximadamente 1."
            )

        margen = resultado_modelo.get("margen")

        if (
            isinstance(margen, bool)
            or not isinstance(margen, (int, float))
            or not math.isfinite(margen)
            or not 0 <= margen <= 1
        ):
            raise ValueError(
                "El margen de la predicción es inválido."
            )

    def evaluar_prediccion(self, resultado_modelo):
        """
        Evalúa la confianza de una predicción del modelo
        para cualquiera de las cuatro categorías.
        """

        # Validar los datos antes de tomar una decisión.
        self.validar_prediccion(resultado_modelo)

        categoria = resultado_modelo["categoria_predicha"]
        probabilidades = resultado_modelo["probabilidades"]
        margen = resultado_modelo["margen"]

        confianza = probabilidades[categoria]

        # Evaluar la incertidumbre en las cuatro categorías.
        confianza_insuficiente = (
            confianza < self.umbral_confianza
        )

        margen_insuficiente = (
            margen < self.umbral_margen
        )

        # Solicitar revisión si existe incertidumbre.
        if confianza_insuficiente or margen_insuficiente:

            motivos = []

            if confianza_insuficiente:
                motivos.append("Confianza insuficiente")

            if margen_insuficiente:
                motivos.append(
                    "Margen reducido entre categorías"
                )

            return {
                "decision": "REVISION_HUMANA",
                "requiere_revision": True,
                "categoria_predicha": categoria,
                "confianza": confianza,
                "margen": margen,
                "motivo": " y ".join(motivos)
            }

        # La predicción tiene suficiente confianza.
        return {
            "decision": "MODERACION_NORMAL",
            "requiere_revision": False,
            "categoria_predicha": categoria,
            "confianza": confianza,
            "margen": margen,
            "motivo": "Predicción suficientemente confiable."
        }


# Instancia compartida del agente.
guardian = SocialTOXGuardian()
