<script setup>
import { computed, ref } from "vue";
import { almacen } from "../almacen";
import { COLORES, transparente } from "../colores";
import Cifra from "../componentes/Cifra.vue";
import Feed from "../componentes/Feed.vue";
import Grafico from "../componentes/Grafico.vue";
import { cierreDeVela, fechaCorta, fechaUTC, fechaHora, hora, numero, pct, tono, usd } from "../formato";
import { DIRECCION } from "../hallazgos";

const r = computed(() => almacen.bot.resumen);
const mantenerBtc = computed(() => {
  const ultimo = almacen.bot.patrimonio.at(-1);
  return ultimo ? { valor: ultimo.mantener_btc, pct: (ultimo.mantener_btc / r.value.saldo_inicial - 1) * 100 } : null;
});
const resumenGrafico = computed(() => mantenerBtc.value &&
  `Hoy el bot vale ${usd(r.value.valor_total)} (${pct(r.value.rentabilidad_pct, 2, true)}); si solo se hubiera comprado BTC el primer día, valdría ${usd(mantenerBtc.value.valor)} (${pct(mantenerBtc.value.pct, 2, true)}).`);
const mostradas = ref(15);
const filtro = ref("todas");
const FILTROS = { todas: "Todas", ganadoras: "Ganadoras", perdedoras: "Perdedoras" };
const filtradas = computed(() => almacen.bot.operaciones.filter((o) =>
  filtro.value === "todas" ? true : filtro.value === "ganadoras" ? o.ganancia > 0 : o.ganancia <= 0));
const config = computed(() => almacen.estado.configuracion);
const costoPorOperacion = computed(() => (config.value.comision + config.value.deslizamiento) * 2 * 100);

const grafico = computed(() => {
  const serie = almacen.bot.patrimonio;
  const paso = Math.max(1, Math.floor(serie.length / 400));   // aligera series largas
  const puntos = serie.filter((_, i) => i % paso === 0 || i === serie.length - 1);
  return {
    etiqueta: "Valor del bot frente a mantener BTC",
    type: "line",
    data: {
      labels: puntos.map((p) => fechaCorta(p.momento)),
      datasets: [
        { label: "Bot", data: puntos.map((p) => p.bot), borderColor: COLORES.accion, borderWidth: 2, pointRadius: 0 },
        { label: "Solo mantener BTC", data: puntos.map((p) => p.mantener_btc), borderColor: COLORES.suave, borderWidth: 1.5, borderDash: [4, 4], pointRadius: 0 },
        { label: "Capital inicial", data: puntos.map(() => r.value.saldo_inicial), borderColor: transparente(COLORES.texto, 0.35), borderWidth: 1, pointRadius: 0 },
      ],
    },
    options: {
      interaction: { mode: "index", intersect: false },
      plugins: { tooltip: { callbacks: { label: (c) => ` ${c.dataset.label}: ${usd(c.raw)}` } } },
      scales: { x: { ticks: { maxTicksLimit: 10 }, grid: { display: false } }, y: { ticks: { callback: (v) => numero(v, 0) } } },
    },
  };
});
</script>

<template>
  <section class="seccion">
    <div>
      <h2>Bot simulado</h2>
      <p class="suave">
        Opera desde el {{ fechaUTC(config.bot_inicio) }} con {{ usd(config.saldo_inicial, 0) }} ficticios y precios reales.
        Con cada alerta del modelo<template v-if="config.filtro_costos_k > 0">, si el movimiento esperado supera {{ config.filtro_costos_k }} veces los costos de la operación
        (≈ {{ pct(config.filtro_costos_k * costoPorOperacion, 1) }})</template>, compra con el {{ pct(config.fraccion_operacion * 100, 0) }} del efectivo y vende 4 horas después,
        pagando {{ pct(config.comision * 100, 1) }} de comisión y {{ pct(config.deslizamiento * 100, 2) }} de deslizamiento por lado.
      </p>
    </div>

    <div class="panel experimento">
      <h3>Un experimento, no una estrategia</h3>
      <p>
        El bot usa el modelo como señal de compra para mostrar qué pasa si se hace: <strong>no es rentable</strong>.
        El modelo anticipa movimientos fuertes, pero no su dirección. Tras una alerta, solo el
        {{ pct(DIRECCION.alcistasConAlerta) }} de los movimientos fuertes fue al alza (normal:
        {{ pct(DIRECCION.alcistasNormal) }}) y el retorno medio a 4 horas fue de {{ pct(DIRECCION.retornoConAlerta, 3, true) }},
        frente a ≈ {{ pct(costoPorOperacion, 1) }} de costos por operación.
      </p>
      <p>
        El filtro de costos hace que pierda menos porque opera menos veces, no porque acierte más: en 2025, elegir
        al azar el mismo número de alertas dio un resultado parecido, y en 2025 y 2026 ninguna regla del bot superó a
        solo mantener BTC después de costos.
      </p>
      <p class="nota">Fuente: evaluación con datos de 2025 y de enero a octubre de 2026 (modelamientos 05 y 07).</p>
    </div>

    <div class="rejilla-cifras">
      <Cifra nombre="Valor total" :valor="usd(r.valor_total)" :detalle="`Efectivo ${usd(r.efectivo)}`" />
      <Cifra nombre="Ganancia o pérdida total" :valor="usd(r.ganancia_total)" :tono="tono(r.ganancia_total)"
             :detalle="`${pct(r.rentabilidad_pct, 2, true)} (mantener BTC: ${pct(mantenerBtc?.pct, 2, true)})`" />
      <Cifra nombre="De operaciones cerradas" :valor="usd(r.ganancia_realizada)" :tono="tono(r.ganancia_realizada)"
             :detalle="r.posicion ? `Más ${usd(r.ganancia_no_realizada)} en la posición abierta` : 'Sin posición abierta'" />
      <Cifra nombre="Operaciones cerradas" :valor="String(r.operaciones)"
             :detalle="r.operaciones ? `${pct(r.porcentaje_ganadoras, 0)} ganadoras` : 'Aún no hay operaciones'" />
    </div>

    <div v-if="r.posicion" class="panel posicion">
      <h3>Posición abierta</h3>
      <p>
        Compró {{ numero(r.posicion.cantidad_btc, 6) }} BTC a {{ usd(r.posicion.precio_entrada) }}
        (probabilidad {{ pct(r.posicion.probabilidad * 100) }}). Hoy valen
        <strong :class="tono(r.ganancia_no_realizada)">{{ usd(r.posicion.valor_actual) }}</strong>.
        Se venderá el {{ fechaHora(cierreDeVela(r.posicion.salida_programada)) }}
      </p>
    </div>

    <div class="panel">
      <h3>Valor del bot frente a solo mantener BTC</h3>
      <Grafico :configuracion="grafico" alto="320px" />
      <p class="resumen-grafico">{{ resumenGrafico }}</p>
    </div>

    <div class="dos-columnas">
      <div class="panel">
        <div class="encabezado-operaciones">
          <h3>Operaciones</h3>
          <div class="segmentos" role="group" aria-label="Filtrar operaciones">
            <button v-for="(nombre, clave) in FILTROS" :key="clave" class="segmento"
                    :aria-pressed="filtro === clave" @click="filtro = clave; mostradas = 15">{{ nombre }}</button>
          </div>
        </div>
        <p v-if="almacen.bot.operaciones.length" class="nota conteo">
          {{ filtradas.length }} {{ filtro === "todas" ? "operaciones cerradas" : filtro }}; se muestran las
          {{ Math.min(mostradas, filtradas.length) }} más recientes.
        </p>
        <div class="solo-escritorio">
          <table class="tabla">
            <thead><tr><th>Compra</th><th>Venta</th><th class="num">Entrada</th><th class="num">Salida</th><th class="num">Resultado</th></tr></thead>
            <tbody>
              <tr v-for="o in filtradas.slice(0, mostradas)" :key="o.entrada">
                <td>{{ fechaHora(cierreDeVela(o.entrada)) }}</td>
                <td>{{ fechaHora(cierreDeVela(o.salida)) }}</td>
                <td class="num">{{ numero(o.precio_entrada) }}</td>
                <td class="num">{{ numero(o.precio_salida) }}</td>
                <td class="num" :class="tono(o.ganancia)">{{ usd(o.ganancia) }} ({{ pct(o.rentabilidad_pct, 2, true) }})</td>
              </tr>
            </tbody>
          </table>
        </div>
        <ul class="solo-movil tarjetas">
          <li v-for="o in filtradas.slice(0, mostradas)" :key="o.entrada">
            <div>
              <span>{{ fechaHora(cierreDeVela(o.entrada)) }} → {{ hora(cierreDeVela(o.salida)) }}</span>
              <span class="suave">{{ numero(o.precio_entrada) }} → {{ numero(o.precio_salida) }}</span>
            </div>
            <strong class="cifra" :class="tono(o.ganancia)">{{ usd(o.ganancia) }}<small>{{ pct(o.rentabilidad_pct, 2, true) }}</small></strong>
          </li>
        </ul>
        <p v-if="!almacen.bot.operaciones.length" class="nota">El bot aún no ha cerrado operaciones. Comprará en la próxima alerta.</p>
        <button v-if="mostradas < filtradas.length" class="boton mas" @click="mostradas += 30">
          Mostrar 30 más
        </button>
      </div>
      <div class="panel actividad">
        <h3>Todo lo que hizo el bot</h3>
        <Feed :eventos="almacen.eventos" :limite="150" con-filtro />
      </div>
    </div>
  </section>
</template>

<style scoped>
.experimento { border-color: var(--accion); background: var(--accion-suave); }
.experimento p { margin: 0 0 0.5rem; }
.posicion { border-color: var(--sube); }
.mas { margin-top: 1rem; }
.conteo { margin: 0 0 0.6rem; }
.encabezado-operaciones { display: flex; justify-content: space-between; align-items: center; gap: 1rem; flex-wrap: wrap; margin-bottom: 0.6rem; }
.segmentos { display: inline-flex; border: 1px solid var(--linea); border-radius: var(--radio-control); padding: 2px; }
.segmento { font: inherit; font-size: 0.88rem; color: var(--texto-suave); background: none; border: 0; border-radius: var(--radio-control); padding: 0.3rem 0.8rem; cursor: pointer; }
.segmento[aria-pressed="true"] { background: var(--panel-claro); color: var(--texto); }
.solo-movil { display: none; }
.tarjetas { list-style: none; margin: 0; padding: 0; }
.tarjetas li { display: flex; justify-content: space-between; align-items: center; gap: 1rem; padding: 0.7rem 0; border-bottom: 1px solid var(--linea); }
.tarjetas li div { display: grid; font-size: 0.88rem; }
.tarjetas strong { text-align: right; display: grid; font-size: 1rem; white-space: nowrap; }
.tarjetas small { font-size: 0.8rem; font-weight: 400; }
@media (max-width: 640px) {
  .solo-escritorio { display: none; }
  .solo-movil { display: block; }
}
.actividad { max-height: 620px; overflow-y: auto; }
</style>
