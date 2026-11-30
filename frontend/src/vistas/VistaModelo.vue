<script setup>
import { computed } from "vue";
import { almacen } from "../almacen";
import { COLORES } from "../colores";
import Cifra from "../componentes/Cifra.vue";
import Grafico from "../componentes/Grafico.vue";
import { numero, pct } from "../formato";
import { DIRECCION } from "../hallazgos";

const m = computed(() => almacen.modelo);
const LINEA_BASE = "Línea base: siempre sube";
const NOMBRES = {
  rango_pct: "Amplitud de la vela", volatilidad_24h: "Volatilidad 24 h", macd_hist: "MACD",
  volumen_rel: "Volumen relativo", presion_compra: "Presión compradora", vol_4h_rel: "Volatilidad 4 h vs 24 h",
  vol_24h_rel: "Volatilidad día vs semana", rango_rel: "Amplitud relativa", retorno_24h: "Retorno 24 h",
  hora_sin: "Hora (seno)", hora_cos: "Hora (coseno)", fin_de_semana: "Fin de semana",
};
const FIGURAS = [
  // [archivo, descripción, ¿ancha?]
  ["21_direccion_movimientos.png", "El mismo modelo anticipa casi igual subidas y bajadas fuertes; tras una alerta aumentan las dos.", true],
  ["22_lineas_base.png", "Frente a reglas simples de volatilidad y hora del día, el modelo mejora poco pero de forma medible.", true],
  ["12_curva_complejidad.png", "Curva de complejidad: con árboles más profundos el modelo memoriza (sobreajuste); la profundidad elegida está donde la validación es máxima y la brecha mínima."],
  ["17_calibracion.png", "Calibración: tras la corrección, cuando el modelo dice 20 % la subida fuerte ocurre cerca del 20 % de las veces."],
  ["14_matriz_curva_pr.png", "Matriz de confusión y curva precisión–recall en 2026, datos que el modelo nunca vio.", true],
  ["16_f1_mensual.png", "F1 mes a mes en 2026 frente a la línea base."],
  ["10_variables_vs_objetivo.png", "Exploración: % de subidas fuertes por decil de cada variable candidata."],
  ["06_estacionalidad.png", "Exploración: movimiento y volumen por día y hora (UTC).", true],
];
const figuras = computed(() => FIGURAS.filter(([archivo]) => m.value.figuras.includes(archivo)));

const base = computed(() => m.value.comparacion_prueba[LINEA_BASE]);
const metricas = computed(() => m.value.metricas_prueba);

const graficoF1 = computed(() => {
  const filas = Object.entries(m.value.comparacion_prueba).sort((a, b) => b[1].F1 - a[1].F1);
  return {
    etiqueta: "F1 en prueba de cada modelo",
    type: "bar",
    data: { labels: filas.map(([n, v]) => `${n}  ${numero(v.F1, 3)}`), datasets: [{ data: filas.map(([, v]) => v.F1),
      backgroundColor: filas.map(([n]) => (n === LINEA_BASE ? COLORES.linea : n === m.value.nombre ? COLORES.dato : COLORES.suave)), borderRadius: 4 }] },
    options: { indexAxis: "y", plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => ` F1 ${numero(c.raw, 3)}` } } },
      scales: { x: { min: 0, ticks: { callback: (v) => numero(v, 2) } }, y: { grid: { display: false } } } },
  };
});

const graficoImportancia = computed(() => {
  const filas = Object.entries(m.value.importancia);
  return {
    etiqueta: "Importancia de cada variable",
    type: "bar",
    data: { labels: filas.map(([v]) => NOMBRES[v] ?? v), datasets: [{ data: filas.map(([, x]) => x),
      backgroundColor: filas.map(([, x]) => (x > 0 ? COLORES.dato : COLORES.linea)), borderRadius: 4 }] },
    options: { indexAxis: "y", plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => ` ${numero(c.raw, 4)}` } } },
      scales: { x: { ticks: { callback: (v) => numero(v, 3) } }, y: { grid: { display: false } } } },
  };
});
</script>

<template>
  <section class="seccion">
    <div class="intro">
      <h2>Cómo se evaluó el modelo</h2>
      <p class="suave">
        El modelo ({{ m.nombre }}) estima la probabilidad de que Bitcoin suba más de una desviación esperada en las
        próximas {{ m.horizonte_h }} horas. Se entrenó con datos de 2021 a 2024, se ajustó con 2025 y se evaluó con
        2026, un año que no vio en ningún momento. Todo lo que sigue son resultados de esa evaluación. La conclusión
        principal: anticipa <strong>cuándo</strong> habrá un movimiento fuerte, no <strong>hacia dónde</strong>.
      </p>
    </div>

    <div class="rejilla-cifras">
      <Cifra nombre="F1 del modelo" :valor="numero(metricas.F1, 3)" :detalle="`Línea base: ${numero(base.F1, 3)}`" tono="sube" />
      <Cifra nombre="Mejora sobre la línea base" :valor="`+${numero(m.mejora_f1.mejora, 3)}`" tono="sube"
             :detalle="`IC 95 %: +${numero(m.mejora_f1.ic_inferior, 3)} a +${numero(m.mejora_f1.ic_superior, 3)}`" />
      <Cifra nombre="Subidas fuertes tras una alerta" :valor="pct(metricas['precisión'] * 100, 1)"
             :detalle="`Al azar: ${pct(base['precisión'] * 100, 1)}`" />
      <Cifra nombre="Capacidad de ordenar (ROC-AUC)" :valor="numero(metricas['ROC-AUC'], 3)" detalle="0,5 es azar; 1 es perfecto" />
    </div>

    <div class="dos-columnas iguales">
      <div class="panel">
        <h3>F1 en 2026 por modelo</h3>
        <Grafico :configuracion="graficoF1" alto="220px" />
        <p class="nota">
          La mejora es estadísticamente significativa: su intervalo de confianza (bootstrap por días) no incluye el cero.
        </p>
      </div>
      <div class="panel">
        <h3>Sin señales de sobreajuste</h3>
        <div class="tabla-desplazable">
        <table class="tabla">
          <thead><tr><th>ROC-AUC</th><th class="num">Entrenamiento</th><th class="num">Validación</th><th class="num">Prueba</th></tr></thead>
          <tbody>
            <tr v-for="(fila, nombre) in m.diagnostico_roc_auc" :key="nombre" :class="{ elegido: nombre === m.nombre }">
              <td>{{ nombre }}</td>
              <td class="num">{{ numero(fila.entrenamiento, 3) }}</td>
              <td class="num">{{ numero(fila['validación'], 3) }}</td>
              <td class="num">{{ numero(fila.prueba, 3) }}</td>
            </tr>
          </tbody>
        </table>
        </div>
        <p class="nota">
          Si el modelo memorizara, rendiría mucho mejor en entrenamiento que en prueba. Aquí las tres cifras son
          parecidas: el modelo generaliza.
        </p>
      </div>
    </div>

    <div class="panel">
      <h3>Qué mira el modelo</h3>
      <Grafico :configuracion="graficoImportancia" alto="380px" />
      <p class="nota">
        Cuánto empeora el modelo si se desordena cada variable. Lo que más pesa es la dinámica de la volatilidad:
        después de días más tranquilos que el promedio llegan los movimientos fuertes.
      </p>
    </div>

    <div class="galeria">
      <figure v-for="[archivo, descripcion, ancha] in figuras" :key="archivo" class="panel" :class="{ ancha }">
        <a :href="`/figuras/${archivo}`" target="_blank" rel="noopener" title="Abrir la imagen en tamaño completo">
          <img :src="`/figuras/${archivo}`" :alt="descripcion" loading="lazy" />
        </a>
        <figcaption>{{ descripcion }}</figcaption>
      </figure>
    </div>

    <div class="panel">
      <h3>¿Anticipa la dirección?</h3>
      <div class="tabla-desplazable">
        <table class="tabla">
          <thead><tr><th>Evento en las 4 h siguientes (2026)</th><th class="num">ROC-AUC del modelo</th></tr></thead>
          <tbody>
            <tr><td>Subida fuerte (su objetivo)</td><td class="num">{{ numero(DIRECCION.rocSubida, 3) }}</td></tr>
            <tr><td>Bajada fuerte</td><td class="num">{{ numero(DIRECCION.rocBajada, 3) }}</td></tr>
            <tr class="elegido"><td>Movimiento fuerte en cualquier dirección</td><td class="num">{{ numero(DIRECCION.rocMovimiento, 3) }}</td></tr>
          </tbody>
        </table>
      </div>
      <p class="nota">
        No. Con la misma probabilidad, el modelo distingue casi igual de bien las bajadas fuertes y rinde mejor con el
        movimiento en cualquier dirección; la diferencia entre subidas y bajadas no es significativa. Tras una alerta, las
        subidas fuertes pasan de {{ pct(DIRECCION.subidasNormal) }} a {{ pct(DIRECCION.subidasConAlerta) }} y las bajadas
        de {{ pct(DIRECCION.bajadasNormal) }} a {{ pct(DIRECCION.bajadasConAlerta) }}: solo el
        {{ pct(DIRECCION.alcistasConAlerta) }} de los movimientos fuertes fue al alza.
      </p>
    </div>

    <div class="panel">
      <h3>¿Se puede ganar dinero con estas alertas?</h3>
      <div class="tabla-desplazable">
        <table class="tabla">
          <thead><tr><th>Estrategia en 2026</th><th class="num">Operaciones</th><th class="num">Neto por operación</th><th class="num">Rango probable (IC 95 %)</th></tr></thead>
          <tbody>
            <tr v-for="(fila, nombre) in m.simulacion" :key="nombre">
              <td>{{ nombre }}</td>
              <td class="num">{{ numero(fila.operaciones, 0) }}</td>
              <td class="num baja">{{ pct(fila['retorno medio neto (%)'], 3, true) }}</td>
              <td class="num">{{ pct(fila['IC 95 % inferior (%)'], 3, true) }} a {{ pct(fila['IC 95 % superior (%)'], 3, true) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p class="nota">
        No. Con comisión y deslizamiento (≈ 0,3 % por operación), todas las estrategias pierden, incluso usando solo las
        alertas más fuertes: el modelo sabe que viene un movimiento grande, pero no hacia dónde. Por eso el bot de esta
        web es un experimento con dinero simulado: muestra que usar el modelo como señal de compra no es rentable. Su
        uso recomendado es como alerta de volatilidad para gestionar el riesgo.
      </p>
    </div>
  </section>
</template>

<style scoped>
.intro { display: grid; gap: 0.5rem; }
.iguales { grid-template-columns: repeat(2, minmax(0, 1fr)); }
@media (max-width: 900px) { .iguales { grid-template-columns: minmax(0, 1fr); } }
tr.elegido td { color: var(--dato); }
.galeria { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--espacio); }
.galeria .ancha { grid-column: 1 / -1; }
@media (max-width: 760px) { .galeria { grid-template-columns: 1fr; } }
.galeria figure { margin: 0; display: grid; gap: 0.75rem; align-content: start; }
.galeria img { width: 100%; border-radius: 8px; background: #fff; display: block; }
.galeria figcaption { font-size: 0.9rem; color: var(--texto-suave); }
</style>
