<script setup>
import { computed, onMounted, ref, watchEffect } from "vue";
import { almacen, cargarTodo, iniciarTiempoReal } from "./almacen";
import { pct, usd } from "./formato";
import VistaAsesor from "./vistas/VistaAsesor.vue";
import VistaBot from "./vistas/VistaBot.vue";
import VistaModelo from "./vistas/VistaModelo.vue";
import VistaPanel from "./vistas/VistaPanel.vue";
import VistaProyecto from "./vistas/VistaProyecto.vue";

// `corto` es el nombre en la barra inferior del celular; `icono`, el trazo SVG de 24 × 24
const vistas = [
  { id: "panel", nombre: "Ahora", corto: "Ahora", componente: VistaPanel,
    icono: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Zm0 4v5l3 2" },
  { id: "bot", nombre: "Bot simulado", corto: "Bot", componente: VistaBot,
    icono: "M7 8h10a3 3 0 0 1 3 3v5a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3v-5a3 3 0 0 1 3-3Zm5-4v4m-3 5h.01m5.99 0h.01" },
  { id: "asesor", nombre: "¿Retirar o dejar?", corto: "Retirar", componente: VistaAsesor,
    icono: "M4 12h16m-8-8 8 8-8 8" },
  { id: "modelo", nombre: "Cómo se evaluó", corto: "Modelo", componente: VistaModelo,
    icono: "M5 19V9m7 10V5m7 14v-7" },
  { id: "proyecto", nombre: "Proyecto", corto: "Proyecto", componente: VistaProyecto,
    icono: "M6 4h9l3 3v13H6V4Zm3 7h6m-6 4h6" },
];
const activa = ref(location.hash.slice(1) || "panel");
const vistaActual = computed(() => (vistas.find((v) => v.id === activa.value) ?? vistas[0]).componente);
const bot = computed(() => almacen.estado?.bot);

function abrir(id) {
  activa.value = id;
  history.replaceState(null, "", `#${id}`);
  window.scrollTo({ top: 0 });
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
  <div class="marco">
    <nav class="menu" aria-label="Secciones">
      <div class="marca">
        <span class="moneda" aria-hidden="true">₿</span>
        <div>
          <strong>Predicción BTC</strong>
          <span class="suave">Hurtado Systems</span>
        </div>
      </div>
      <a v-for="vista in vistas" :key="vista.id" :href="`#${vista.id}`" class="enlace"
         :aria-current="activa === vista.id ? 'page' : undefined" @click.prevent="abrir(vista.id)">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="vista.icono" /></svg>
        <span class="nombre-largo">{{ vista.nombre }}</span>
        <span class="nombre-corto">{{ vista.corto }}</span>
      </a>
      <div v-if="bot" class="mini-bot">
        <span class="suave">Bot simulado</span>
        <span class="cifra">{{ usd(bot.valor_total) }}</span>
        <span :class="bot.rentabilidad_pct >= 0 ? 'sube' : 'baja'">
          {{ pct(bot.rentabilidad_pct, 2, true) }} desde {{ usd(bot.saldo_inicial, 0) }}
        </span>
      </div>
    </nav>

    <div class="contenido">
      <header class="barra">
        <div v-if="almacen.estado" class="precio">
          <span class="cifra">{{ usd(almacen.estado.precio) }}</span>
          <span class="par suave">BTC/USDT</span>
        </div>
        <span class="conexion" :class="{ activa: almacen.conectado }">
          {{ almacen.conectado ? "En vivo" : "Reconectando…" }}
        </span>
      </header>

      <main>
        <p v-if="almacen.error && !almacen.estado" class="panel aviso-error" role="alert">{{ almacen.error }}</p>
        <div v-else-if="!almacen.estado" class="esqueleto" aria-busy="true">
          <p class="suave">Cargando datos del mercado y reconstruyendo el bot…</p>
          <div class="fila"><div class="bloque grande" /><div class="bloque grande" /></div>
          <div class="bloque medio" />
        </div>
        <component v-else :is="vistaActual" />
      </main>

      <footer class="pie">
        Dinero simulado con precios reales de Binance. Proyecto académico; no es asesoría financiera.
      </footer>
    </div>
  </div>
</template>

<style scoped>
/* Computador: menú lateral fijo. Celular (< 900 px): barra de pestañas abajo. */
.marco { display: grid; grid-template-columns: 236px minmax(0, 1fr); min-height: 100vh; }
.menu {
  position: sticky; top: 0; height: 100vh; display: flex; flex-direction: column; gap: 0.25rem;
  padding: 1.5rem 0.9rem; background: var(--fondo-hondo); border-right: 1px solid var(--linea);
}
.marca { display: flex; align-items: center; gap: 0.7rem; padding: 0 0.5rem 1.5rem; }
.marca strong { font-family: var(--letra-titulo); font-size: 1.05rem; display: block; line-height: 1.15; white-space: nowrap; }
.marca span { font-size: 0.8rem; }
.moneda {
  display: grid; place-items: center; width: 2.25rem; height: 2.25rem; border-radius: 50%; flex-shrink: 0;
  background: var(--accion); color: var(--fondo); font-weight: 800; font-size: 1.15rem;
}
.enlace {
  display: flex; align-items: center; gap: 0.7rem; padding: 0.7rem 0.75rem; border-radius: 10px;
  color: var(--texto-suave); text-decoration: none; font-weight: 500;
}
.enlace svg { width: 1.2rem; height: 1.2rem; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; flex-shrink: 0; }
.enlace:hover { color: var(--texto); background: var(--panel); }
.enlace[aria-current="page"] { color: var(--fondo); background: var(--accion); font-weight: 600; }
.nombre-corto { display: none; }
.mini-bot {
  margin-top: auto; display: flex; flex-direction: column; gap: 0.15rem; padding: 1rem 0.75rem 0;
  border-top: 1px solid var(--linea); font-size: 0.85rem;
}
.mini-bot .cifra { font-size: 1.3rem; }

.contenido { min-width: 0; padding: 0 clamp(1rem, 2.5vw, 2rem); display: flex; flex-direction: column; }
.barra {
  position: sticky; top: 0; z-index: 10; display: flex; justify-content: space-between; align-items: center; gap: 1rem;
  padding-block: 1rem; background: var(--fondo); border-bottom: 1px solid var(--linea);
}
.precio { display: flex; align-items: baseline; gap: 0.5rem; }
.precio .cifra { font-size: 1.4rem; font-weight: 600; white-space: nowrap; }
.par { font-size: 0.8rem; }
.conexion { font-size: 0.88rem; color: var(--texto-suave); display: flex; align-items: center; gap: 0.45rem; }
.conexion::before { content: ""; width: 0.55rem; height: 0.55rem; border-radius: 50%; background: var(--baja); }
.conexion.activa { color: var(--sube); }
.conexion.activa::before { background: var(--sube); box-shadow: 0 0 0 4px rgba(52, 211, 153, 0.18); }
main { flex: 1; }

.esqueleto { display: grid; gap: var(--espacio); padding-block: var(--espacio); }
.esqueleto .fila { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: var(--espacio); }
.bloque { height: 110px; border-radius: var(--radio-panel); background: var(--panel); animation: pulso 1.4s ease-in-out infinite; }
.bloque.grande { height: 240px; }
.bloque.medio { height: 320px; }
@keyframes pulso { 50% { opacity: 0.55; } }
.aviso-error { margin-top: 2rem; border-color: var(--accion); }
.pie { padding-block: 1.5rem 2.5rem; font-size: 0.85rem; color: var(--texto-suave); border-top: 1px solid var(--linea); }

@media (max-width: 900px) {
  .marco { grid-template-columns: minmax(0, 1fr); }
  .menu {
    position: fixed; inset: auto 0 0 0; top: auto; height: auto; z-index: 20; flex-direction: row; gap: 0;
    padding: 0.35rem 0.25rem calc(0.5rem + env(safe-area-inset-bottom)); border-right: 0; border-top: 1px solid var(--linea);
  }
  .marca, .mini-bot, .nombre-largo { display: none; }
  .nombre-corto { display: inline; }
  .enlace {
    flex: 1; flex-direction: column; gap: 0.2rem; padding: 0.45rem 0; min-height: 44px;
    font-size: 0.72rem; border-radius: 8px;
  }
  .enlace[aria-current="page"] { color: var(--accion); background: none; }
  .contenido { padding-bottom: 4.5rem; }
  .precio .cifra { font-size: 1.15rem; }
}
</style>
