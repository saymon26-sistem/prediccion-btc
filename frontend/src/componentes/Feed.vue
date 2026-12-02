<script setup>
import { computed, ref } from "vue";
import { fechaHora } from "../formato";

const props = defineProps({ eventos: Array, limite: { type: Number, default: 40 }, conFiltro: Boolean });
const soloAcciones = ref(true);
const visibles = computed(() =>
  props.eventos.filter((e) => !(props.conFiltro && soloAcciones.value && e.tipo === "analisis")).slice(0, props.limite),
);
const ETIQUETAS = { analisis: "Análisis", senal: "Alerta", compra: "Compra", venta: "Venta", sistema: "Sistema" };
</script>

<template>
  <div>
    <label v-if="conFiltro" class="filtro">
      <input type="checkbox" v-model="soloAcciones" /> Ocultar los análisis horarios sin alerta
    </label>
    <p v-if="!visibles.length" class="nota">Todavía no hay actividad. El bot analiza cada vela al cerrar la hora.</p>
    <ol class="feed">
      <li v-for="evento in visibles" :key="`${evento.momento}-${evento.tipo}`" :class="[evento.tipo, { nuevo: evento.nuevo }]">
        <div class="cabecera">
          <span class="tipo">{{ ETIQUETAS[evento.tipo] ?? evento.tipo }}</span>
          <time :datetime="evento.momento">{{ fechaHora(evento.momento) }}</time>
        </div>
        <p>{{ evento.mensaje }}</p>
      </li>
    </ol>
  </div>
</template>

<style scoped>
.filtro { display: flex; gap: 0.5rem; align-items: center; font-size: 0.9rem; color: var(--texto-suave); margin-bottom: 0.75rem; }
.feed { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.1rem; }
li { padding: 0.65rem 0 0.65rem 0.9rem; border-left: 2px solid var(--linea); }
li.senal { border-left-color: var(--accion); }
li.compra { border-left-color: var(--sube); }
li.venta { border-left-color: var(--texto); }
li.sistema { border-left-color: var(--texto-suave); }
.cabecera { display: flex; justify-content: space-between; gap: 1rem; font-size: 0.82rem; color: var(--texto-suave); }
.tipo { font-weight: 600; color: var(--texto); }
li.senal .tipo { color: var(--accion); }
li.compra .tipo { color: var(--sube); }
li p { font-size: 0.92rem; }
li.nuevo { animation: llegada 2.5s ease-out; }
@keyframes llegada { from { background: var(--accion-suave); } to { background: transparent; } }
li.analisis p { color: var(--texto-suave); }
</style>
