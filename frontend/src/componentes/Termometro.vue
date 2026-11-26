<script setup>
// Barra de probabilidad con dos referencias: lo normal (frecuencia histórica) y el umbral de señal.
import { computed } from "vue";
import { pct } from "../formato";

const props = defineProps({ probabilidad: Number, umbral: Number, tasaBase: Number });
const ESCALA = 0.4; // la barra llega hasta 40 %: las probabilidades calibradas casi nunca pasan de ahí
const posicion = (valor) => `${Math.min(valor / ESCALA, 1) * 100}%`;
const supera = computed(() => props.probabilidad >= props.umbral);
</script>

<template>
  <div class="termometro" role="meter" :aria-valuenow="probabilidad" aria-valuemin="0" :aria-valuemax="ESCALA"
       :aria-label="`Probabilidad de subida fuerte: ${pct(probabilidad * 100)}`">
    <div class="pista">
      <div class="relleno" :class="{ supera }" :style="{ width: posicion(probabilidad) }" />
      <div class="marca normal" :style="{ left: posicion(tasaBase) }"><span>Lo normal {{ pct(tasaBase * 100) }}</span></div>
      <div class="marca umbral" :style="{ left: posicion(umbral) }"><span>Umbral de señal {{ pct(umbral * 100) }}</span></div>
    </div>
    <div class="escala"><span>0 %</span><span>20 %</span><span>40 %</span></div>
  </div>
</template>

<style scoped>
.termometro { padding-top: 2.6rem; }
.pista { position: relative; height: 1.1rem; background: var(--fondo-hondo); border-radius: 999px; border: 1px solid var(--linea); }
.relleno { height: 100%; border-radius: 999px; background: var(--texto-suave); transition: width 0.6s ease; }
.relleno.supera { background: var(--ambar); }
.marca { position: absolute; top: -0.45rem; bottom: -0.45rem; width: 2px; background: var(--texto); }
.marca span { position: absolute; bottom: calc(100% + 0.3rem); left: 50%; transform: translateX(-50%); white-space: nowrap; font-size: 0.82rem; color: var(--texto-suave); }
.marca.normal span { transform: translateX(-100%); }
.marca.umbral { background: var(--ambar); }
.marca.umbral span { transform: translateX(0); color: var(--ambar); }
.escala { display: flex; justify-content: space-between; font-size: 0.8rem; color: var(--texto-suave); margin-top: 0.4rem; }
</style>
