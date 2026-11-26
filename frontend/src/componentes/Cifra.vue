<script setup>
defineProps({ nombre: String, valor: String, detalle: String, tono: { type: String, default: "" } });
</script>

<template>
  <div class="cifra-bloque">
    <span class="nombre">{{ nombre }}</span>
    <span class="cifra valor" :class="tono">{{ valor }}</span>
    <span v-if="detalle" class="detalle">{{ detalle }}</span>
  </div>
</template>

<style scoped>
.cifra-bloque { background: var(--panel); padding: 1rem 1.15rem; display: flex; flex-direction: column; gap: 0.2rem; }
.nombre { font-size: 0.88rem; color: var(--texto-suave); }
.valor { font-size: 1.45rem; font-weight: 600; }
.detalle { font-size: 0.85rem; color: var(--texto-suave); }
</style>
