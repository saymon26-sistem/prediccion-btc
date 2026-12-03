<script setup>
import { computed, ref } from "vue";
import { almacen } from "../almacen";
import { COLORES, transparente } from "../colores";
import Cifra from "../componentes/Cifra.vue";
import Feed from "../componentes/Feed.vue";
import Grafico from "../componentes/Grafico.vue";
import Termometro from "../componentes/Termometro.vue";
import { cierreDeVela, fechaHora, hora, numero, pct, usd } from "../formato";
import { DIRECCION } from "../hallazgos";

const LINEA_BASE = "Línea base: siempre sube";
const RANGOS = { "24 h": 24, "72 h": 72, "7 días": 168 };

const p = computed(() => almacen.estado.prediccion);
const posicion = computed(() => almacen.estado.bot.posicion);
const veces = computed(() => p.value.probabilidad / p.value.tasa_base);

// Movimiento mínimo que exige el filtro de costos: k veces lo que cuesta comprar y vender
const configuracion = computed(() => almacen.estado.configuracion);
const minimoPct = computed(() => configuracion.value.filtro_costos_k * (configuracion.value.comision + configuracion.value.deslizamiento) * 2 * 100);

// Qué hace el bot con la vela actual: comprar solo si hay alerta, el movimiento cubre los costos y no hay posición
const decision = computed(() => {
  const cubreCostos = configuracion.value.filtro_costos_k === 0 || p.value.movimiento_esperado_pct > minimoPct.value;
  if (p.value.senal && !posicion.value && cubreCostos) {
    return { accion: "Comprar", compra: true, texto: `Hay alerta: ${pct(p.value.probabilidad * 100)} supera el umbral de ${pct(p.value.umbral * 100)}.` };
  }
  if (posicion.value) {
    return { accion: "Mantener", compra: false,
      texto: `Ya hay una posición abierta de ${usd(posicion.value.invertido)}; se vende a las ${hora(posicion.value.salida_programada)}` };
  }
  if (p.value.senal) {
    return { accion: "Esperar", compra: false,
      texto: `Hay alerta, pero el movimiento esperado (± ${pct(p.value.movimiento_esperado_pct, 2)}) no cubre ${configuracion.value.filtro_costos_k} veces los costos (${pct(minimoPct.value, 2)}).` };
  }
  return { accion: "Esperar", compra: false, texto: `Sin alerta: ${pct(p.value.probabilidad * 100)} está bajo el umbral de ${pct(p.value.umbral * 100)}.` };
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
const frenteAMantener = computed(() => {
  const ultimo = almacen.bot?.patrimonio.at(-1);
  return ultimo ? almacen.estado.bot.rentabilidad_pct - (ultimo.mantener_btc / almacen.estado.bot.saldo_inicial - 1) * 100 : null;
});

const confianza = computed(() => {
  const modelo = almacen.modelo;
  if (!modelo) return null;
  const { comision, deslizamiento } = almacen.estado.configuracion;
  return {
    f1: modelo.metricas_prueba.F1,
    f1Base: modelo.comparacion_prueba[LINEA_BASE]?.F1,
    costo: (comision + deslizamiento) * 2 * 100,
  };
});

// ------------------------------------------------------------------ gráfico de velas y probabilidad
const rango = ref("72 h");
const velas = computed(() => almacen.velas.slice(-RANGOS[rango.value]));
const resumen = computed(() => {
  const lista = velas.value;
  const senales = lista.filter((v) => v.senal).length;
  const cambio = (lista.at(-1).cierre / lista[0].cierre - 1) * 100;
  const maxima = Math.max(...lista.map((v) => v.probabilidad)) * 100;
  return `En las últimas ${rango.value} el precio cambió ${pct(cambio, 2, true)}, hubo ${senales} ${senales === 1 ? "hora" : "horas"} con alerta y la probabilidad más alta fue ${pct(maxima)}.`;
});

const grafico = computed(() => {
  const lista = velas.value;
  const colorVela = lista.map((v) => (v.cierre >= v.apertura ? COLORES.sube : COLORES.baja));
  const umbral = p.value.umbral * 100;
  return {
    etiqueta: `Velas de precio y probabilidad del modelo en las últimas ${rango.value}`,
    type: "bar",
    data: {
      labels: lista.map((v) => fechaHora(v.momento)),
      datasets: [
        { label: "Rango", data: lista.map((v) => [v.minimo, v.maximo]), backgroundColor: colorVela,
          barPercentage: 0.12, categoryPercentage: 1, grouped: false, yAxisID: "precio", order: 3 },
        { label: "Apertura y cierre", data: lista.map((v) => [v.apertura, v.cierre]), backgroundColor: colorVela,
          barPercentage: 0.7, categoryPercentage: 1, grouped: false, yAxisID: "precio", order: 2 },
        { label: "Alerta", type: "line", data: lista.map((v) => (v.senal ? v.maximo * 1.002 : null)), showLine: false,
          pointRadius: 4, pointBackgroundColor: COLORES.accion, pointBorderWidth: 0, yAxisID: "precio", order: 1 },
        { label: "Probabilidad", data: lista.map((v) => v.probabilidad * 100), grouped: false, yAxisID: "prob", order: 2,
          backgroundColor: lista.map((v) => (v.senal ? COLORES.dato : transparente(COLORES.dato, 0.4))), barPercentage: 0.7, categoryPercentage: 1 },
        { label: "Umbral", type: "line", data: lista.map(() => umbral), borderColor: COLORES.accion, borderDash: [5, 4],
          borderWidth: 1, pointRadius: 0, yAxisID: "prob", order: 1 },
      ],
    },
    options: {
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: false },
        tooltip: {
          filter: (item) => item.dataset.label !== "Rango" && item.dataset.label !== "Umbral" && item.raw != null,
          callbacks: {
            label: (c) => {
              const vela = lista[c.dataIndex];
              if (c.dataset.label === "Apertura y cierre") return ` Abre ${numero(vela.apertura)} · cierra ${numero(vela.cierre)}`;
              if (c.dataset.label === "Probabilidad") return ` Probabilidad ${numero(c.raw, 1)} % (umbral ${numero(umbral, 1)} %)`;
              return " Alerta del modelo";
            },
          },
        },
      },
      scales: {
        x: { ticks: { maxTicksLimit: window.innerWidth < 600 ? 4 : 8, callback: (_, i) => hora(lista[i].momento) }, grid: { display: false } },
        // Ejes apilados: la probabilidad ocupa la franja de abajo y el precio las 3/4 partes de arriba
        prob: { stack: "panel", stackWeight: 1.2, offset: true, min: 0, max: 40, grid: { display: false },
          ticks: { stepSize: 20, callback: (v) => `${v} %` } },
        precio: { stack: "panel", stackWeight: 3, offset: true, beginAtZero: false, grace: "2%",
          ticks: { callback: (v) => numero(v, 0) } },
      },
    },
  };
});
</script>

<template>
  <section class="seccion">
    <div class="arriba">
      <div class="panel protagonista">
        <div class="lectura">
          <div class="titulo-alerta">
            <h2>Alerta de movimiento fuerte</h2>
            <span class="estado" :class="{ activa: p.senal }">{{ p.senal ? "Alerta activa" : "Sin alerta" }}</span>
          </div>
          <span class="suave">Probabilidad del modelo en las próximas 4 horas</span>
          <span class="cifra probabilidad">{{ pct(p.probabilidad * 100) }}</span>
          <p>{{ numero(veces, 1) }} veces lo normal. Un movimiento fuerte supera ± {{ pct(p.movimiento_esperado_pct, 2) }} en 4 horas.</p>
          <p class="nota">
            Anticipa la intensidad, no la dirección: tras una alerta, solo el {{ pct(DIRECCION.alcistasConAlerta, 0) }}
            de los movimientos fuertes fue al alza.
          </p>
        </div>
        <div class="decision">
          <span class="suave">Bot simulado (experimento)</span>
          <span class="insignia" :class="{ compra: decision.compra }">{{ decision.accion }}</span>
          <p>{{ decision.texto }}</p>
          <p class="nota">Vela analizada: la que cerró el {{ fechaHora(cierreDeVela(p.vela)) }}</p>
        </div>
        <Termometro class="termometro" :probabilidad="p.probabilidad" :umbral="p.umbral" :tasa-base="p.tasa_base" />
      </div>

      <div class="rejilla-cifras cifras">
        <Cifra nombre="Próximo análisis en" :valor="proximoAnalisis" detalle="Al cerrar la vela de cada hora" />
        <Cifra nombre="Movimiento normal en 4 h" :valor="`± ${pct(p.movimiento_esperado_pct, 2)}`" detalle="Según la volatilidad de 24 h" />
        <Cifra nombre="Volatilidad del día" :valor="`${numero(p.vol_24h_rel, 2)} ×`" :detalle="`Mercado ${regimen}`" />
        <Cifra nombre="Bot frente a mantener BTC" :valor="pct(frenteAMantener, 2, true)"
               :tono="frenteAMantener == null ? '' : frenteAMantener >= 0 ? 'sube' : 'baja'"
               detalle="Diferencia de rentabilidad" />
      </div>
    </div>

    <div class="dos-columnas">
      <div class="panel">
        <div class="cabecera-grafico">
          <h3>Precio y probabilidad</h3>
          <div class="rangos" role="group" aria-label="Periodo del gráfico">
            <button v-for="(_, nombre) in RANGOS" :key="nombre" type="button" class="segmento"
                    :aria-pressed="rango === nombre" @click="rango = nombre">{{ nombre }}</button>
          </div>
        </div>
        <Grafico :configuracion="grafico" alto="380px" />
        <p class="resumen-grafico">{{ resumen }}</p>
        <p class="nota">
          Arriba, velas de 1 hora (verde: cerró más alto; rojo: más bajo) y en naranja las horas con alerta, en las que
          el bot compra. Abajo, la probabilidad del modelo en violeta; la línea punteada es el umbral de alerta.
        </p>
      </div>
      <div class="panel actividad">
        <h3>Actividad en vivo</h3>
        <Feed :eventos="almacen.eventos" :limite="12" />
      </div>
    </div>

    <div v-if="confianza" class="panel confianza">
      <h3>Antes de usar la alerta para comprar</h3>
      <div>
        <span class="cifra">{{ pct(DIRECCION.alcistasConAlerta) }} al alza</span>
        <span class="nota">
          de los movimientos fuertes tras una alerta (normal: {{ pct(DIRECCION.alcistasNormal) }}): no indica la dirección
        </span>
      </div>
      <div>
        <span class="cifra">F1 {{ numero(confianza.f1, 2) }} frente a {{ numero(confianza.f1Base, 2) }}</span>
        <span class="nota">detecta subidas fuertes mejor que el azar, porque detecta movimientos fuertes</span>
      </div>
      <div>
        <span class="cifra">Con costos, pierde</span>
        <span class="nota">comisión y deslizamiento suman {{ numero(confianza.costo, 1) }} % por operación</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.arriba { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: var(--espacio); }
.protagonista {
  display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 1.25rem 2rem; align-items: end;
  border-color: var(--dato); padding: clamp(1.25rem, 3vw, 2rem);
}
.lectura { display: grid; gap: 0.5rem; }
.probabilidad { font-size: clamp(3.5rem, 8vw, 5.5rem); font-weight: 800; line-height: 0.9; letter-spacing: -0.03em; color: var(--dato); }
.titulo-alerta { display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem 0.75rem; }
.titulo-alerta h2 { margin: 0; font-size: 1.3rem; }
.estado {
  font-size: 0.82rem; font-weight: 600; padding: 0.2rem 0.7rem; border-radius: 999px;
  color: var(--texto-suave); border: 1px solid var(--linea);
}
.estado.activa { color: var(--fondo); background: var(--dato); border-color: var(--dato); }
.decision { display: grid; gap: 0.6rem; justify-items: start; }
.insignia {
  font-family: var(--letra-titulo); font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em;
  padding: 0.35rem 1rem; border-radius: 999px; background: var(--panel-claro); color: var(--texto);
}
.insignia.compra { background: var(--accion); color: var(--fondo); }
.termometro { grid-column: 1 / -1; }
.cifras { grid-template-columns: repeat(2, minmax(0, 1fr)); align-content: stretch; }

.cabecera-grafico { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem; }
.rangos { display: flex; gap: 0.25rem; }
.segmento {
  font: inherit; font-size: 0.85rem; color: var(--texto-suave); background: var(--fondo-hondo);
  border: 1px solid var(--linea); border-radius: 999px; padding: 0.35rem 0.85rem; cursor: pointer; min-height: 36px;
}
.segmento[aria-pressed="true"] { background: var(--texto); color: var(--fondo); border-color: var(--texto); }
.actividad { max-height: 520px; overflow-y: auto; }

.confianza { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1.5rem; align-items: center; background: var(--fondo-hondo); }
.confianza h3 { margin: 0; }
.confianza div { display: grid; gap: 0.15rem; }
.confianza .cifra { font-size: 1.3rem; font-weight: 600; }

@media (max-width: 1100px) {
  .arriba { grid-template-columns: minmax(0, 1fr); }
}
@media (max-width: 700px) {
  .protagonista { grid-template-columns: minmax(0, 1fr); }
  .confianza { grid-template-columns: minmax(0, 1fr); gap: 1rem; }
}
</style>
