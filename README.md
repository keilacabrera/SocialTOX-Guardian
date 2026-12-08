# SocialTOX Guardian

**Extensión inteligente para la moderación de comentarios ofensivos mediante agentes de inteligencia artificial, revisión humana y análisis complementario con Gemini.**

## 1. Descripción del proyecto

**SocialTOX Guardian** es una extensión del proyecto académico [SocialTOX](https://github.com/keilacabrera/SocialTOX), un sistema de detección y clasificación de comentarios ofensivos que utiliza técnicas de Procesamiento de Lenguaje Natural (PLN) y modelos de Machine Learning.

Guardian incorpora un agente inteligente que participa en el flujo de moderación, evalúa los resultados de clasificación y determina cuándo un comentario puede continuar por el proceso habitual o necesita intervención humana.

Cuando una predicción presenta niveles insuficientes de confianza o margen de decisión, Guardian deriva el caso a una instancia de revisión humana. Además, integra Gemini como herramienta de análisis complementario para proporcionar información contextual al administrador.

La decisión final de moderación permanece bajo la responsabilidad del administrador. Gemini no sustituye al modelo de clasificación, no aplica sanciones ni resuelve automáticamente las revisiones humanas.

## 2. Objetivos

- Integrar un agente inteligente al sistema de moderación SocialTOX.
- Evaluar las predicciones del modelo de clasificación y detectar casos que requieren revisión humana.
- Gestionar las revisiones pendientes y conservar su historial.
- Incorporar un análisis complementario mediante Gemini.
- Mantener la intervención humana como instancia de decisión final.
- Garantizar la persistencia de las revisiones y sus resultados.

## 3. Sistema de clasificación SocialTOX

El sistema base utiliza un modelo de Machine Learning para clasificar los comentarios en cuatro categorías:

| Categoría | Descripción |
|---|---|
| `NO` | Comentario no ofensivo. |
| `NOE` | Lenguaje vulgar u obsceno no ofensivo. |
| `OFG` | Lenguaje ofensivo dirigido a un grupo. |
| `OFP` | Lenguaje ofensivo dirigido a una persona. |

### Modelo seleccionado

Durante el desarrollo de SocialTOX se entrenaron y compararon dos modelos de clasificación:

| Modelo | Accuracy | F1 Macro |
|---|---:|---:|
| Regresión Logística | 83.93 % | 64.57 % |
| XGBoost | 83.08 % | 54.81 % |

Se seleccionó la **Regresión Logística** como modelo principal debido a su mejor resultado en F1 Macro, métrica que permite evaluar el rendimiento considerando las distintas clases.

## 4. Características de SocialTOX Guardian

### 4.1. Evaluación de predicciones

Guardian recibe los resultados generados por el modelo de SocialTOX y evalúa su nivel de confianza y margen de decisión.

A partir de esta evaluación puede determinar dos tipos de comportamiento:

- `MODERACION_NORMAL`: la predicción presenta condiciones suficientes para continuar con el flujo habitual.
- `REVISION_HUMANA`: la predicción requiere intervención del administrador debido a una confianza insuficiente, un margen reducido u otras condiciones de incertidumbre.

Guardian contempla las cuatro categorías del sistema de clasificación: `NO`, `NOE`, `OFG` y `OFP`.

### 4.2. Gestión de revisiones humanas

Cuando un comentario requiere revisión, Guardian registra el caso y conserva información relevante para su evaluación:

- Comentario original.
- Categoría predicha.
- Probabilidades de clasificación.
- Nivel de confianza.
- Margen de decisión.
- Motivo de derivación.
- Estado de la revisión.
- Categoría final y observaciones del administrador.

El administrador puede consultar las revisiones pendientes y resolverlas mediante la interfaz de la aplicación.

La gestión de revisiones incorpora mecanismos de reserva y resolución para evitar que una misma revisión sea procesada simultáneamente por más de una operación.

### 4.3. Análisis complementario con Gemini

Guardian integra Gemini como herramienta de apoyo para el administrador.

Cuando se registra una revisión humana, el sistema puede solicitar un análisis complementario en segundo plano. Este análisis proporciona:

- Interpretación del comentario.
- Indicios ofensivos identificados.
- Posibles elementos de ambigüedad contextual.
- Categoría sugerida.
- Justificación del análisis.
- Indicación sobre la necesidad de contexto adicional.

El resultado se almacena junto con la revisión y puede consultarse desde el panel de administración.

**Importante:** Gemini no reemplaza la clasificación de SocialTOX ni toma decisiones de moderación. Su función es aportar información adicional para facilitar la evaluación humana.

### 4.4. Persistencia de información

Las revisiones humanas y sus análisis complementarios se almacenan en una base de datos SQLite.

Esto permite conservar la información entre ejecuciones del backend y recuperar los casos registrados sin depender exclusivamente de estructuras temporales en memoria.

## 5. Arquitectura del sistema

SocialTOX Guardian se integra en la arquitectura existente de SocialTOX mediante los siguientes componentes:

| Componente | Responsabilidad |
|---|---|
| Frontend (Vue.js) | Interfaz de usuario y panel de revisiones humanas. |
| Backend (FastAPI) | API, coordinación del flujo de moderación e integración de Guardian. |
| Modelo de Machine Learning | Clasificación automática de comentarios. |
| SocialTOX Guardian | Evaluación de predicciones y derivación a revisión humana. |
| Gemini | Análisis complementario de comentarios que requieren revisión. |
| SQLite | Persistencia de revisiones y análisis complementarios. |

### Flujo general de funcionamiento

1. El usuario introduce un comentario en la interfaz.
2. El backend recibe el comentario y solicita su clasificación.
3. El modelo SocialTOX devuelve la categoría predicha y sus probabilidades.
4. Guardian evalúa la predicción.
5. Si las condiciones lo permiten, continúa el proceso habitual de moderación.
6. Si existe incertidumbre, se registra una revisión humana.
7. Gemini realiza un análisis complementario en segundo plano.
8. El administrador consulta la información y establece la decisión final.

## 6. Tecnologías utilizadas

| Tecnología | Aplicación |
|---|---|
| Python | Desarrollo del backend y del agente. |
| FastAPI | Construcción de la API. |
| Uvicorn | Servidor ASGI para ejecutar el backend. |
| Vue.js | Desarrollo de la interfaz web. |
| SQLite | Almacenamiento persistente de revisiones. |
| Google Gemini API | Análisis complementario mediante IA generativa. |
| Scikit-learn | Entrenamiento y evaluación de modelos. |
| Pandas y NumPy | Manipulación y procesamiento de datos. |
| TF-IDF | Representación numérica de comentarios. |
| XGBoost | Modelo utilizado en los experimentos comparativos. |

## 7. Estructura del proyecto

```text
SocialTOX-Guardian/
│
├── api/
│   ├── guardian/
│   │   ├── agent.py
│   │   ├── gemini_service.py
│   │   ├── gemini_task.py
│   │   └── review_store.py
│   │
│   ├── main.py
│   ├── moderation_service.py
│   └── ...
│
├── data/
│   ├── raw/
│   └── processed/
│
├── frontend/
│   └── src/
│
├── models/
├── notebooks/
├── resultados/
├── src/
│
├── requirements.txt
├── .env.example
├── .gitignore
├── CONTRIBUCIONES.md
└── README.md
```

*La estructura representa los componentes principales; pueden existir otros módulos y archivos auxiliares.*

## 8. Instalación y configuración

### Requisitos previos

- Python 3.13 o superior, compatible con las dependencias del proyecto.
- Node.js y npm.
- Git.

### 8.1. Clonar el repositorio

```bash
git clone https://github.com/keilacabrera/SocialTOX-Guardian.git
cd SocialTOX-Guardian
```

### 8.2. Crear y activar el entorno virtual

En Windows:

```bash
python -m venv venv
venv\Scripts\activate
```

En Linux o macOS:

```bash
python -m venv venv
source venv/bin/activate
```

### 8.3. Instalar dependencias del backend

```bash
pip install -r requirements.txt
```

### 8.4. Configurar variables de entorno

Crear un archivo `.env` en la raíz del proyecto y configurar las variables necesarias:

```env
GEMINI_API_KEY=tu_clave_de_api
GEMINI_MODEL=gemini-3.8-flash
SOCIALTOX_SESSION_SECRET=tu_clave_de_sesion
```

La clave de Gemini se utiliza para habilitar el análisis complementario. No se debe publicar el archivo `.env` ni compartir sus credenciales.

### 8.5. Instalar dependencias del frontend

```bash
cd frontend
npm install
```

## 9. Ejecución del sistema

Se deben iniciar el backend y el frontend en terminales independientes.

### Backend

Desde la raíz del proyecto, con el entorno virtual activado:

```bash
python -m uvicorn api.main:app --reload
```

La API estará disponible en:

```text
http://127.0.0.1:8000
```

La documentación interactiva de los endpoints estará disponible en:

```text
http://127.0.0.1:8000/docs
```

### Frontend

Desde la carpeta `frontend`:

```bash
npm run dev
```

La dirección local de acceso será la indicada por Vite en la terminal, normalmente:

```text
http://localhost:5173
```

## 10. Estado del proyecto

SocialTOX Guardian cuenta con la integración del agente de moderación, evaluación de predicciones, gestión de revisiones humanas, almacenamiento persistente mediante SQLite y análisis complementario con Gemini.

Se han realizado pruebas funcionales de los distintos componentes, incluyendo la validación de respuestas de Gemini, la persistencia de los análisis, la recuperación de revisiones y la conservación de la decisión final bajo responsabilidad humana.

El proyecto tiene carácter académico y constituye una evolución del sistema SocialTOX original.

## 11. Autores y contribuciones

**Proyecto base:** SocialTOX.

**Extensión:** SocialTOX Guardian.

El repositorio documenta la evolución del sistema base y la incorporación del agente inteligente, su integración con el backend, la gestión de revisiones humanas, la persistencia de información y el análisis complementario mediante Gemini.

Para conocer el detalle de los cambios y las contribuciones, consultar [`CONTRIBUCIONES.md`](CONTRIBUCIONES.md).