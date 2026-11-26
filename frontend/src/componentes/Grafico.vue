<script setup>
// Envoltorio de Chart.js: recrea el gráfico cuando cambia la configuración.
import { Chart, registerables } from "chart.js";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

Chart.register(...registerables);
Chart.defaults.color = "#9db2b9";
Chart.defaults.font.family = '"Instrument Sans", sans-serif';
Chart.defaults.borderColor = "rgba(36, 80, 95, 0.6)";
Chart.defaults.scale.ticks.maxRotation = 0;
Chart.defaults.scale.ticks.autoSkipPadding = 12;

const props = defineProps({ configuracion: { type: Object, required: true }, alto: { type: String, default: "320px" } });
const lienzo = ref(null);
let grafico = null;

function dibujar() {
  grafico?.destroy();
  grafico = new Chart(lienzo.value, {
    ...props.configuracion,
    options: { responsive: true, maintainAspectRatio: false, animation: false, ...props.configuracion.options },
  });
}

onMounted(dibujar);
watch(() => props.configuracion, dibujar);
onBeforeUnmount(() => grafico?.destroy());
</script>

<template>
  <div class="grafico" :style="{ height: alto }"><canvas ref="lienzo" role="img" :aria-label="configuracion.etiqueta" /></div>
</template>

<style scoped>
.grafico { position: relative; width: 100%; }
</style>
