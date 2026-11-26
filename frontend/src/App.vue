<script setup>
import { computed, onMounted, ref, watchEffect } from "vue";
import { almacen, cargarTodo, iniciarTiempoReal } from "./almacen";
import { usd } from "./formato";
import VistaAsesor from "./vistas/VistaAsesor.vue";
import VistaBot from "./vistas/VistaBot.vue";
import VistaModelo from "./vistas/VistaModelo.vue";
import VistaPanel from "./vistas/VistaPanel.vue";
import VistaProyecto from "./vistas/VistaProyecto.vue";

const vistas = [
  { id: "panel", nombre: "Ahora", componente: VistaPanel },
  { id: "bot", nombre: "Bot simulado", componente: VistaBot },
  { id: "asesor", nombre: "¿Retirar o dejar?", componente: VistaAsesor },
  { id: "modelo", nombre: "Cómo se evaluó", componente: VistaModelo },
  { id: "proyecto", nombre: "Proyecto", componente: VistaProyecto },
];
const activa = ref(location.hash.slice(1) || "panel");
const vistaActual = computed(() => (vistas.find((v) => v.id === activa.value) ?? vistas[0]).componente);

function abrir(id) {
  activa.value = id;
  history.replaceState(null, "", `#${id}`);
}

watchEffect(() => {
  document.title = almacen.estado ? `${usd(almacen.estado.precio, 0)} · Predicción BTC` : "Predicción BTC · Hurtado Systems";
});

onMounted(async () => {
  window.addEventListener("hashchange", () => (activa.value = location.hash.slice(1) || "panel"));
  await cargarTodo();
  iniciarTiempoReal();
});
</script>

<template>
  <header class="barra">
    <div class="contenedor barra-interior">
      <div class="marca">
        <span class="moneda" aria-hidden="true">₿</span>
        <div>
          <strong>Predicción BTC</strong>
          <span class="suave">Hurtado Systems</span>
        </div>
      </div>
      <div class="precio" v-if="almacen.estado">
        <span class="cifra">{{ usd(almacen.estado.precio) }}</span>
        <span class="conexion" :class="{ activa: almacen.conectado }">
          <span class="texto-conexion">{{ almacen.conectado ? "En vivo" : "Reconectando…" }}</span>
        </span>
      </div>
    </div>
    <nav class="contenedor pestanas" aria-label="Secciones">
      <button v-for="vista in vistas" :key="vista.id" class="pestana"
              :aria-current="activa === vista.id ? 'page' : undefined" @click="abrir(vista.id)">
        {{ vista.nombre }}
      </button>
    </nav>
  </header>

  <main class="contenedor">
    <p v-if="almacen.error && !almacen.estado" class="panel aviso-error" role="alert">{{ almacen.error }}</p>
    <div v-else-if="!almacen.estado" class="esqueleto" aria-busy="true">
      <p class="suave">Cargando datos del mercado y reconstruyendo el bot…</p>
      <div class="bloque grande" /><div class="fila"><div class="bloque" /><div class="bloque" /><div class="bloque" /></div>
      <div class="bloque medio" />
    </div>
    <component v-else :is="vistaActual" />
  </main>

  <footer class="contenedor pie">
    Dinero simulado con precios reales de Binance. Proyecto académico; no es asesoría financiera.
  </footer>
</template>

<style scoped>
.barra { background: var(--fondo-hondo); border-bottom: 1px solid var(--linea); position: sticky; top: 0; z-index: 10; }
.barra-interior { display: flex; justify-content: space-between; align-items: center; padding-block: 0.9rem; gap: 1rem; }
.marca { display: flex; align-items: center; gap: 0.75rem; }
.marca strong { font-family: var(--letra-titulo); font-size: 1.15rem; display: block; line-height: 1.1; }
.marca span { font-size: 0.85rem; }
.moneda {
  display: grid; place-items: center; width: 2.4rem; height: 2.4rem; border-radius: 50%;
  background: var(--ambar); color: var(--fondo); font-weight: 800; font-size: 1.3rem;
}
.precio { display: flex; align-items: center; gap: 1rem; }
.precio .cifra { font-size: 1.25rem; font-weight: 600; white-space: nowrap; }
.conexion { font-size: 0.85rem; color: var(--texto-suave); display: flex; align-items: center; gap: 0.4rem; }
.conexion::before { content: ""; width: 0.55rem; height: 0.55rem; border-radius: 50%; background: var(--baja); }
.conexion.activa::before { background: var(--sube); box-shadow: 0 0 0 4px rgba(63, 181, 154, 0.18); }
.pestanas { display: flex; gap: 0.25rem; overflow-x: auto; }
.pestana {
  font: inherit; font-weight: 500; color: var(--texto-suave); background: none; border: none;
  padding: 0.65rem 0.9rem; cursor: pointer; border-bottom: 2px solid transparent; white-space: nowrap;
}
.pestana:hover { color: var(--texto); }
.pestana[aria-current="page"] { color: var(--texto); border-bottom-color: var(--ambar); }
.esqueleto { display: grid; gap: var(--espacio); padding-block: var(--espacio); }
.esqueleto .fila { display: grid; grid-template-columns: repeat(3, 1fr); gap: var(--espacio); }
.bloque { height: 110px; border-radius: var(--radio-panel); background: var(--panel); animation: pulso 1.4s ease-in-out infinite; }
.bloque.grande { height: 280px; }
.bloque.medio { height: 220px; }
@keyframes pulso { 50% { opacity: 0.55; } }
.aviso-error { margin-top: 2rem; border-color: var(--ambar); }
.pie { padding-block: 1.5rem 2.5rem; font-size: 0.85rem; color: var(--texto-suave); border-top: 1px solid var(--linea); }
.marca strong { white-space: nowrap; }
@media (max-width: 600px) {
  .marca div span { display: none; }
  .precio .cifra { font-size: 1rem; }
  .barra-interior { gap: 0.5rem; }
  .marca { gap: 0.5rem; }
  .moneda { width: 2rem; height: 2rem; font-size: 1.1rem; }
  .marca strong { font-size: 1rem; }
  .texto-conexion { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
}
</style>
