<script setup>
import { reactive } from 'vue'
import StatCard from './StatCard.vue'
import { CATEGORIAS_INFO } from '../utils/datasetOffendES'

defineProps({
  stats: Object,
  loading: Boolean,
  error: String,
  updated: String,
  history: Array,
  revisiones: {
    type: Array,
    default: () => [],
  },
  loadingGuardian: Boolean,
  errorGuardian: String,

  resolvingGuardianId: {
    type: Number,
    default: null,
  },
})

const emit = defineEmits([
  'refresh',
  'analyze',
  'refreshGuardian',
  'resolveGuardian',
])

const formulariosRevision = reactive({})
const categorias = ['NO', 'NOE', 'OFP', 'OFG']

function obtenerFormulario(revisionId) {
  if (!formulariosRevision[revisionId]) {
    formulariosRevision[revisionId] = {
      categoria: '',
      observaciones: '',
    }
  }

  return formulariosRevision[revisionId]
}

function resolverRevision(revisionId) {
  const formulario = obtenerFormulario(revisionId)

  if (!formulario.categoria) return

  emit(
    'resolveGuardian',
    revisionId,
    formulario.categoria,
    formulario.observaciones,
  )
}
</script>
<template>
  <section>
    <div class="dashboard-intro">
      <div>
        <p class="eyebrow">VISIBILIDAD EN TIEMPO REAL</p>
        <h2>Conversaciones más seguras.<br />Decisiones más claras.</h2>
        <p>Detecta lenguaje ofensivo y comprende cada resultado con SocialTOX.</p>
      </div>
      <button class="btn-primary-analyze" @click="$emit('analyze')">Analizar comentario ↗</button>
    </div>
    <div class="section-label">
      <h2>Actividad del sistema</h2>
      <button class="btn-choose-file" :disabled="loading" @click="$emit('refresh')">
        {{ loading ? 'Actualizando…' : 'Actualizar' }}
      </button>
    </div>
    <p v-if="error" class="error-banner" role="alert">
      {{ error }}
      <span v-if="stats"
        >Se muestran los últimos datos recibidos; pueden estar desactualizados.</span
      >
    </p>
    <p v-if="!stats" class="empty-state-card" role="status">
      {{
        loading
          ? 'Consultando estadísticas…'
          : 'Sin estadísticas disponibles. Comprueba la conexión y actualiza.'
      }}
    </p>
    <div class="stats-grid">
      <StatCard
        label="Comentarios analizados"
        :value="stats?.total_comentarios"
        detail="Total registrado por el servidor"
      /><StatCard
        label="No ofensivos"
        :value="stats?.categorias?.NO"
        detail="Categoría NO"
        tone="green"
      /><StatCard
        label="Lenguaje vulgar"
        :value="stats?.categorias?.NOE"
        detail="Categoría NOE"
        tone="amber"
      /><StatCard
        label="Comentarios ofensivos"
        :value="stats?.comentarios_ofensivos"
        detail="Categorías OFP + OFG"
        tone="red"
      />
    </div>
    <div class="dashboard-grid">
      <article class="content-card">
        <h2 class="card-heading">Distribución de resultados</h2>
        <p class="card-subheading">Las cuatro categorías reales del modelo.</p>
        <div v-for="(cat, code) in CATEGORIAS_INFO" :key="code" class="distribution-row">
          <div>
            <span :style="{ color: cat.color }">{{ code }} · {{ cat.nombre }}</span
            ><strong>{{ stats ? stats.categorias[code] : '—' }}</strong>
          </div>
          <div class="distribution-track">
            <div
              :style="{
                width:
                  (stats?.total_comentarios
                    ? (stats.categorias[code] / stats.total_comentarios) * 100
                    : 0) + '%',
                background: cat.color,
              }"
            ></div>
          </div>
        </div>
        <p v-if="stats?.total_comentarios === 0" class="card-subheading">
          Todavía no se han registrado análisis.
        </p>
      </article>
      <article class="content-card">
        <h2 class="card-heading">Moderación y rendimiento</h2>
        <p class="card-subheading">Indicadores operativos del servidor.</p>
        <dl class="operational-list">
          <div>
            <dt>Infracciones registradas</dt>
            <dd>{{ stats?.infracciones_registradas ?? '—' }}</dd>
          </div>
          <div>
            <dt>Restricciones aplicadas</dt>
            <dd>{{ stats?.restricciones_aplicadas ?? '—' }}</dd>
          </div>
          <div>
            <dt>Latencia media</dt>
            <dd>{{ stats ? stats.latencia_promedio_ms + ' ms' : '—' }}</dd>
          </div>
        </dl>
        <p class="data-footnote">
          Actualización cada 5 segundos. Los contadores se reinician con el servidor.<br />Última
          actualización: {{ updated || 'Pendiente' }}
        </p>
      </article>
    </div>
    <article class="content-card">
      <h2 class="card-heading">Actividad reciente de esta página</h2>
      <p class="card-subheading">Últimos análisis de tu visita. Se borran al recargar.</p>
      <div v-if="!history.length" class="empty-state-card">
        <h3>Tu primer análisis empieza aquí</h3>
        <p>Escribe un comentario para conocer su clasificación.</p>
        <button class="btn-primary-analyze" @click="$emit('analyze')">
          Analizar un comentario
        </button>
      </div>
      <div v-for="item in history.slice(0, 4)" :key="item.id" class="recent-row">
        <div>
          <p>{{ item.comentario }}</p>
          <small>{{ item.fecha }}</small>
        </div>
        <span class="sentiment-pill" :class="'pill-' + item.categoria.toLowerCase()">{{
          item.categoria
        }}</span>
      </div>
    </article>

        <!-- SOCIALTOX GUARDIAN -->
    <section class="guardian-section">
      <div class="section-label">
        <div>
          <h2>SocialTOX Guardian</h2>
          <p class="card-subheading">
            Revisiones humanas de comentarios que requieren atención.
          </p>
        </div>

        <button
          class="btn-choose-file"
          :disabled="loadingGuardian"
          @click="emit('refreshGuardian')"
        >
          {{ loadingGuardian ? 'Actualizando…' : 'Actualizar revisiones' }}
        </button>
      </div>

      <p v-if="errorGuardian" class="error-banner" role="alert">
        {{ errorGuardian }}
      </p>

      <p v-if="!revisiones.length" class="empty-state-card">
        {{
          loadingGuardian
            ? 'Consultando revisiones pendientes…'
            : 'No hay revisiones humanas pendientes.'
        }}
      </p>

      <article
        v-for="revision in revisiones"
        :key="revision.id"
        class="content-card guardian-review"
      >
        <div class="section-label">
          <h3>Revisión #{{ revision.id }}</h3>
          <span class="sentiment-pill">
            {{ revision.estado }}
          </span>
        </div>

        <p class="card-subheading">Comentario original</p>
        <blockquote class="guardian-comment">
          {{ revision.comentario }}
        </blockquote>

        <div class="guardian-metrics">
          <p>
            <strong>Categoría predicha:</strong>
            {{ revision.categoria_predicha }}
          </p>
          <p>
            <strong>Confianza:</strong>
            {{ revision.confianza ?? 'No disponible' }}
          </p>
          <p>
            <strong>Margen:</strong>
            {{ revision.margen ?? 'No disponible' }}
          </p>
        </div>

        <div v-if="revision.motivo" class="guardian-gemini">
          <h4>Motivo de revisión:</h4>
          <p>{{ revision.motivo }}</p>
        </div>

        <div class="probabilities-list">
          <!-- <h4>Probabilidades del modelo</h4> -->
          <div
            v-for="categoria in categorias"
            :key="categoria"
            class="prob-row"
          >
            
            <div class="prob-label-group">
              <span class="category-dot" :class="'dot-' + categoria.toLowerCase()"></span>
              <span class="prob-name">{{ CATEGORIAS_INFO[categoria]?.nombre || categoria }}</span>
            </div>
            <div class="prob-bar-container">
              <div
                class="prob-bar-fill"
                :class="'bar-' + categoria.toLowerCase()"
                :style="{ width: `${revision.probabilidades[categoria] * 100}%` }"
              ></div>
            </div>
              <span class="prob-value">{{ (revision.probabilidades[categoria] * 100).toFixed(1) }} %</span>
          </div>
        </div>

        <div class="guardian-gemini">
          <h4>Análisis de Gemini</h4>
          <p>
            <strong>Estado:</strong>
            {{ revision.estado_analisis_gemini || 'No disponible' }}
          </p>

          <template
            v-if="
              revision.estado_analisis_gemini === 'COMPLETADO' &&
              revision.analisis_gemini
            "
          >
            <p>
              <strong>Interpretación:</strong>
              {{ revision.analisis_gemini.interpretacion }}
            </p>
            <p>
              <strong>Indicios ofensivos:</strong>
              {{ revision.analisis_gemini.indicios_ofensivos }}
            </p>
            <p>
              <strong>Contexto ambiguo:</strong>
              {{ revision.analisis_gemini.contexto_ambiguo }}
            </p>
            <p>
              <strong>Categoría sugerida:</strong>
              {{ revision.analisis_gemini.categoria_sugerida }}
            </p>
            <p>
              <strong>Justificación:</strong>
              {{ revision.analisis_gemini.justificacion }}
            </p>
            <p>
              <strong>¿Requiere contexto adicional?:</strong>
              {{ revision.analisis_gemini.requiere_contexto_adicional ? 'Sí' : 'No' }}
            </p>
          </template>

          <p v-else-if="revision.estado_analisis_gemini === 'PENDIENTE'">
            Gemini todavía está analizando este comentario.
          </p>

          <p v-else-if="revision.estado_analisis_gemini === 'ERROR'">
            No fue posible completar el análisis de Gemini. La revisión humana sigue disponible.
          </p>

          <p v-else>
            No hay análisis de Gemini disponible.
          </p>
        </div>

        <div class="guardian-resolution">
          <h4>Resolución del administrador</h4>

          <label :for="`categoria-${revision.id}`">
            Categoría definitiva
          </label>

          <select
            :id="`categoria-${revision.id}`"
            v-model="obtenerFormulario(revision.id).categoria"
          >
            <option value="" disabled>Selecciona una categoría</option>
            <option v-for="categoria in categorias" :key="categoria" :value="categoria">
              {{ categoria }}
            </option>
          </select>

          <label :for="`observaciones-${revision.id}`">
            Observaciones (opcional)
          </label>

          <textarea
            :id="`observaciones-${revision.id}`"
            v-model="obtenerFormulario(revision.id).observaciones"
            rows="3"
            placeholder="Explica brevemente tu decisión..."
          ></textarea>

          <button
            class="btn-primary-analyze"
            :disabled="
              !obtenerFormulario(revision.id).categoria ||
              resolvingGuardianId !== null
            "
            @click="resolverRevision(revision.id)"
          >
            {{
              resolvingGuardianId === revision.id
                ? 'Resolviendo…'
                : 'Resolver revisión'
            }}
          </button>
        </div>
      </article>
    </section>
  </section>
</template>
