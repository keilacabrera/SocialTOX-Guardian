
<script setup>
import { ref, watch, nextTick } from 'vue'

const props = defineProps({
  consultarChatGuardian: {
    type: Function,
    required: true,
  },
  resultadoAnalisis: {
    type: Object,
    default: null,
  },
})

const mensaje = ref('')
const mensajes = ref([
  {
    id: 1,
    autor: 'guardian',
    texto: '¡Hola! Soy SocialTOX Guardian. Puedo explicarte las categorías, predicciones, niveles de confianza, revisiones humanas y reglas de moderación de SocialTOX. ¿En qué puedo ayudarte?',
  },
])
const enviando = ref(false)
const errorChat = ref('')
const historialRef = ref(null)

const contextoPrediccion = () => {
  if (!props.resultadoAnalisis) return null

  return {
    categoria: props.resultadoAnalisis.categoria,
    probabilidad: props.resultadoAnalisis.probabilidad,
    probabilidades: props.resultadoAnalisis.probabilidades,
    margen: props.resultadoAnalisis.margen,
    moderacion: props.resultadoAnalisis.moderacion,
  }
}

async function desplazarAlFinal() {
  await nextTick()
  if (historialRef.value) {
    historialRef.value.scrollTop = historialRef.value.scrollHeight
  }
}

watch(
  () => props.resultadoAnalisis,
  () => {
    // El contexto se actualiza con la última predicción.
    // No se envía automáticamente ningún mensaje.
  },
)

async function enviarMensaje() {
  const texto = mensaje.value.trim()

  if (!texto || enviando.value) return

  errorChat.value = ''
  mensaje.value = ''

  mensajes.value.push({
    id: Date.now(),
    autor: 'usuario',
    texto,
  })

  await desplazarAlFinal()
  enviando.value = true

  try {
    const respuesta = await props.consultarChatGuardian(
      texto,
      contextoPrediccion(),
    )

    mensajes.value.push({
      id: Date.now() + 1,
      autor: 'guardian',
      texto: respuesta.respuesta,
    })
  } catch (error) {
    errorChat.value =
      error.message || 'SocialTOX Guardian no está disponible temporalmente.'
  } finally {
    enviando.value = false
    await desplazarAlFinal()
  }
}
</script>

<template>
  <section class="guardian-chat-card">
    <header class="guardian-chat-header">
      <div class="guardian-avatar">
        <span>G</span>
      </div>

      <div>
        <h3>SocialTOX Guardian</h3>
        <p>Asistente de consulta y orientación</p>
      </div>

      <span class="guardian-status">
        <span class="status-dot"></span>
        Disponible
      </span>
    </header>

    <div ref="historialRef" class="guardian-chat-messages" aria-live="polite">
      <article
        v-for="item in mensajes"
        :key="item.id"
        class="guardian-message"
        :class="item.autor"
      >
        <span class="message-author">
          {{ item.autor === 'usuario' ? 'Tú' : 'Guardian' }}
        </span>
        <p>{{ item.texto }}</p>
      </article>

      <div v-if="enviando" class="guardian-typing">
        Guardian está preparando una respuesta...
      </div>
    </div>

    <p v-if="errorChat" class="guardian-chat-error" role="alert">
      {{ errorChat }}
    </p>

    <form class="guardian-chat-form" @submit.prevent="enviarMensaje">
      <input
        v-model="mensaje"
        type="text"
        maxlength="2000"
        placeholder="Pregunta algo sobre SocialTOX..."
        :disabled="enviando"
        aria-label="Mensaje para SocialTOX Guardian"
      />

      <button type="submit" :disabled="enviando || !mensaje.trim()">
        {{ enviando ? 'Enviando...' : 'Enviar' }}
      </button>
    </form>

    <footer class="guardian-chat-footer">
      Guardian ofrece explicaciones complementarias. No sustituye las
      decisiones del modelo ni la resolución humana de revisiones.
    </footer>
  </section>
</template>

<style scoped>
.guardian-chat-card {
  background: var(--card-bg, #fff);
  border: 1px solid var(--border-color, #e2e8f0);
  border-radius: 14px;
  padding: 18px;
  margin-bottom: 20px;
  min-width: 0;
}

.guardian-chat-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border-color, #e2e8f0);
}

.guardian-avatar {
  width: 42px;
  height: 42px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: #2563eb;
  color: white;
  font-weight: 700;
  font-size: 18px;
  flex-shrink: 0;
}

.guardian-chat-header h3 {
  margin: 0;
  font-size: 16px;
}

.guardian-chat-header p {
  margin: 3px 0 0;
  color: #64748b;
  font-size: 12px;
}

.guardian-status {
  margin-left: auto;
  font-size: 11px;
  color: #15803d;
  display: flex;
  align-items: center;
  gap: 5px;
  white-space: nowrap;
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #22c55e;
}

.guardian-chat-messages {
  height: 260px;
  overflow-y: auto;
  padding: 14px 2px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.guardian-message {
  max-width: 88%;
  padding: 10px 13px;
  border-radius: 12px;
  font-size: 13px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}

.guardian-message p {
  margin: 4px 0 0;
  white-space: pre-wrap;
}

.guardian-message.guardian {
  align-self: flex-start;
  background: #f1f5f9;
  color: #1e293b;
  border-bottom-left-radius: 3px;
}

.guardian-message.usuario {
  align-self: flex-end;
  background: #2563eb;
  color: white;
  border-bottom-right-radius: 3px;
}

.message-author {
  font-size: 11px;
  font-weight: 700;
  opacity: 0.8;
}

.guardian-typing {
  color: #64748b;
  font-size: 12px;
  font-style: italic;
}

.guardian-chat-error {
  color: #b91c1c;
  font-size: 12px;
  margin: 0 0 10px;
}

.guardian-chat-form {
  display: flex;
  gap: 8px;
}

.guardian-chat-form input {
  flex: 1;
  min-width: 0;
  padding: 11px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 9px;
  font-size: 13px;
}

.guardian-chat-form button {
  padding: 10px 17px;
  border: none;
  border-radius: 9px;
  background: #2563eb;
  color: white;
  font-weight: 600;
  cursor: pointer;
}

.guardian-chat-form button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.guardian-chat-footer {
  margin-top: 12px;
  color: #64748b;
  font-size: 11px;
  line-height: 1.4;
}

@media (max-width: 480px) {
  .guardian-chat-header {
    flex-wrap: wrap;
  }

  .guardian-chat-form button {
    padding: 10px 12px;
  }
}
</style>
