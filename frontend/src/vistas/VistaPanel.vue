<script setup>
import { computed } from "vue";
import { almacen } from "../almacen";
import Cifra from "../componentes/Cifra.vue";
import Feed from "../componentes/Feed.vue";
import Grafico from "../componentes/Grafico.vue";
import Termometro from "../componentes/Termometro.vue";
import { cierreDeVela, fechaCortaUTC, fechaHora, numero, pct, usd } from "../formato";

const p = computed(() => almacen.estado.prediccion);
const veces = computed(() => p.value.probabilidad / p.value.tasa_base);
const botOcupado = computed(() => Boolean(almacen.estado.bot.posicion));
const variacion24h = computed(() => {
  const velas = almacen.velas;
  return velas.length > 24 ? (almacen.estado.precio / velas.at(-25).cierre - 1) * 100 : null;
});
// Las velas cierran en punto; el bot las analiza en el siguiente minuto
const proximoAnalisis = computed(() => {
  const proxima = new Date(almacen.ahora);
  proxima.setUTCMinutes(60, 30, 0);
  const segundos = Math.max(0, Math.round((proxima - almacen.ahora) / 1000));
  return `${Math.floor(segundos / 60)}:${String(segundos % 60).padStart(2, "0")}`;
});
const regimen = computed(() => {
  const r = p.value.vol_24h_rel;
  if (r < 0.8) return "más tranquilo que su promedio semanal";
  if (r > 1.2) return "más agitado que su promedio semanal";
  return "en su nivel habitual";
});

const ultimas72 = computed(() => almacen.velas.slice(-72));
const resumen72 = computed(() => {
  const velas = ultimas72.value;
  const senales = velas.filter((v) => v.senal).length;
  const cambio = (velas.at(-1).cierre / velas[0].cierre - 1) * 100;
  const maxima = Math.max(...velas.map((v) => v.probabilidad)) * 100;
  return `En las últimas 72 horas el precio cambió ${pct(cambio, 2, true)}, hubo ${senales} ${senales === 1 ? "hora" : "horas"} con señal y la probabilidad más alta fue ${pct(maxima)}.`;
});
const mantenerBtc = computed(() => {
  const serie = almacen.bot?.patrimonio ?? [];
  return serie.length ? (serie.at(-1).mantener_btc / almacen.estado.bot.saldo_inicial - 1) * 100 : null;
});

const grafico = computed(() => {
  const velas = ultimas72.value;
  return {
    etiqueta: "Precio de cierre y probabilidad de subida fuerte en las últimas 72 horas",
    type: "line",
    data: {
      labels: velas.map((v) => new Date(v.momento).toLocaleTimeString("es-CO", { timeZone: "America/Bogota", hour: "2-digit", minute: "2-digit", hour12: false })),
      datasets: [
        { label: "Precio (USDT)", data: velas.map((v) => v.cierre), borderColor: "#e8eef0", borderWidth: 1.5,
          pointRadius: velas.map((v) => (v.senal ? 4 : 0)), pointBackgroundColor: "#f2a33a", pointBorderWidth: 0,
          yAxisID: "precio", tension: 0.2 },
        { label: "Probabilidad", data: velas.map((v) => v.probabilidad * 100), borderColor: "rgba(242,163,58,0.55)",
          backgroundColor: "rgba(242,163,58,0.10)", fill: true, borderWidth: 1, pointRadius: 0, yAxisID: "prob", stepped: true },
        { label: "Umbral de señal", data: velas.map(() => p.value.umbral * 100), borderColor: "#f2a33a",
          borderDash: [5, 4], borderWidth: 1, pointRadius: 0, yAxisID: "prob" },
      ],
    },
    options: {
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { labels: { boxWidth: 12 } },
        tooltip: { callbacks: { label: (c) => c.datasetIndex === 0 ? ` Precio ${numero(c.raw)}` : ` ${c.dataset.label} ${numero(c.raw, 1)} %` } } },
      scales: {
        x: { ticks: { maxTicksLimit: window.innerWidth < 600 ? 5 : 12 }, grid: { display: false } },
        precio: { position: "left", ticks: { callback: (v) => numero(v, 0) } },
        prob: { position: "right", min: 0, max: 50, grid: { display: false }, ticks: { callback: (v) => `${v} %` } },
      },
    },
  };
});
</script>

<template>
  <section class="seccion">
    <div class="panel protagonista">
      <p class="pregunta">¿Subirá Bitcoin más de lo normal en las próximas 4 horas?</p>
      <div class="respuesta">
        <span class="cifra probabilidad" :class="{ alerta: p.senal }">{{ pct(p.probabilidad * 100) }}</span>
        <p class="lectura">
          de probabilidad, <strong>{{ numero(veces, 1) }} veces lo normal</strong>.
          <template v-if="p.senal && !botOcupado">Supera el umbral: <strong class="ambar">el modelo da señal de compra.</strong></template>
          <template v-else-if="p.senal">Supera el umbral, pero el bot ya tiene una posición abierta y espera a cerrarla.</template>
          <template v-else>Está por debajo del umbral: sin señal.</template>
        </p>
      </div>
      <Termometro :probabilidad="p.probabilidad" :umbral="p.umbral" :tasa-base="p.tasa_base" />
      <p class="nota">
        "Subir más de lo normal" significa superar {{ pct(p.movimiento_esperado_pct, 2) }} en 4 horas
        (llegar a {{ usd(p.precio_objetivo) }}), según la volatilidad reciente. Última vela analizada: la que cerró el
        {{ fechaHora(cierreDeVela(p.vela)) }}
      </p>
    </div>

    <div class="rejilla-cifras">
      <Cifra nombre="Precio BTC" :valor="usd(almacen.estado.precio)"
             :detalle="variacion24h == null ? 'Actualizado cada minuto' : `${pct(variacion24h, 2, true)} en 24 horas`" />
      <Cifra nombre="Próximo análisis en" :valor="proximoAnalisis" detalle="Al cerrar la vela de cada hora" />
      <Cifra nombre="Volatilidad del día" :valor="`${numero(p.vol_24h_rel, 2)} ×`" :detalle="`El mercado está ${regimen}`" />
      <Cifra :nombre="`Bot simulado desde el ${fechaCortaUTC(almacen.estado.configuracion.bot_inicio)}`"
             :valor="pct(almacen.estado.bot.rentabilidad_pct, 2, true)"
             :tono="almacen.estado.bot.rentabilidad_pct >= 0 ? 'sube' : 'baja'"
             :detalle="`Mantener BTC en el mismo periodo: ${pct(mantenerBtc, 2, true)}`" />
    </div>

    <div class="dos-columnas">
      <div class="panel">
        <h3>Últimas 72 horas</h3>
        <Grafico :configuracion="grafico" alto="340px" />
        <p class="resumen-grafico">{{ resumen72 }}</p>
        <p class="nota">Los puntos ámbar sobre el precio marcan las horas con señal; la línea punteada es el umbral.</p>
      </div>
      <div class="panel actividad">
        <h3>Actividad en vivo</h3>
        <Feed :eventos="almacen.eventos" :limite="12" />
      </div>
    </div>
  </section>
</template>

<style scoped>
.protagonista { display: grid; gap: 1.25rem; padding: clamp(1.25rem, 3vw, 2.25rem); background: linear-gradient(160deg, var(--panel-claro), var(--panel) 55%); }
.pregunta { font-family: var(--letra-titulo); font-size: clamp(1.15rem, 2vw, 1.4rem); color: var(--texto-suave); }
.respuesta { display: flex; align-items: baseline; gap: 1rem; flex-wrap: wrap; }
.probabilidad { font-size: clamp(3.5rem, 9vw, 6rem); font-weight: 800; line-height: 0.9; letter-spacing: -0.03em; }
.probabilidad.alerta { color: var(--ambar); }
.lectura { font-size: 1.15rem; max-width: 40ch; }
.ambar { color: var(--ambar); }
.actividad { max-height: 460px; overflow-y: auto; }
</style>
