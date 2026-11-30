<script setup>
import { computed } from "vue";
import { almacen } from "../almacen";
import Cifra from "../componentes/Cifra.vue";
import Metas from "../componentes/Metas.vue";
import { numero, pct, tono, usd } from "../formato";

const a = computed(() => almacen.asesor);
const m = computed(() => a.value.metricas);
const intervalo = computed(() => {
  const ic = m.value.intervalo_95_operacion_pct;
  if (!ic) return null;
  const limite = Math.max(Math.abs(ic.inferior), Math.abs(ic.superior), 0.1) * 1.3;
  const x = (v) => `${((v + limite) / (2 * limite)) * 100}%`;
  const lectura = ic.superior < 0 ? "Todo el rango está en pérdida: la estrategia pierde de forma consistente."
    : ic.inferior > 0 ? "Todo el rango está en ganancia: hay evidencia de una ventaja real."
    : "El rango cruza el cero: todavía no se puede saber si gana o pierde.";
  return { ...ic, media: m.value.rentabilidad_media_operacion_pct, izquierda: x(ic.inferior), ancho: `calc(${x(ic.superior)} - ${x(ic.inferior)})`,
           puntoMedio: x(m.value.rentabilidad_media_operacion_pct), lectura,
           tono: ic.superior < 0 ? "baja" : ic.inferior > 0 ? "sube" : "neutro" };
});
const COLORES = { dejar: "sube", retirar: "baja", retirar_parcial: "accion", sin_ganancias: "neutro", datos_insuficientes: "neutro" };
</script>

<template>
  <section class="seccion">
    <Metas />

    <h2 class="subtitulo">Análisis del asesor</h2>
    <div class="panel veredicto" :class="COLORES[a.veredicto]">
      <p class="suave">¿Conviene retirar las ganancias del bot o dejarlas trabajando?</p>
      <h2 class="titulo">{{ a.titulo }}</h2>
      <ul class="razones">
        <li v-for="razon in a.razones" :key="razon">{{ razon }}</li>
      </ul>
      <p class="nota">{{ a.aviso }}</p>
    </div>

    <div class="rejilla-cifras">
      <Cifra nombre="Resultado del bot" :valor="pct(m.rentabilidad_pct, 2, true)" :tono="tono(m.rentabilidad_pct)"
             :detalle="usd(m.ganancia_total)" />
      <Cifra nombre="Solo mantener BTC" :valor="pct(m.rentabilidad_mantener_btc_pct, 2, true)"
             :tono="tono(m.rentabilidad_mantener_btc_pct)" detalle="Comprar el día de inicio y no hacer nada" />
      <Cifra nombre="Peor caída desde un máximo" :valor="pct(m.caida_maxima_pct, 2)" tono="baja"
             detalle="Lo máximo que llegó a perder desde su mejor momento" />
      <Cifra nombre="Rentabilidad media por operación" :valor="pct(m.rentabilidad_media_operacion_pct, 3, true)"
             :tono="tono(m.rentabilidad_media_operacion_pct)"
             :detalle="m.intervalo_95_operacion_pct
               ? `Rango probable: ${pct(m.intervalo_95_operacion_pct.inferior, 3, true)} a ${pct(m.intervalo_95_operacion_pct.superior, 3, true)}`
               : 'Se necesitan al menos 5 operaciones'" />
    </div>

    <div v-if="intervalo" class="panel">
      <h3>¿Gana o pierde por operación?</h3>
      <div class="intervalo" role="img" :aria-label="`Rango probable de la rentabilidad por operación: de ${pct(intervalo.inferior, 3, true)} a ${pct(intervalo.superior, 3, true)}. ${intervalo.lectura}`">
        <div class="eje">
          <div class="cero"><span>0 %</span></div>
          <div class="rango" :class="intervalo.tono" :style="{ left: intervalo.izquierda, width: intervalo.ancho }" />
          <div class="punto" :style="{ left: intervalo.puntoMedio }" />
        </div>
        <div class="extremos"><span>Pérdida</span><span>Ganancia</span></div>
      </div>
      <p class="resumen-grafico">
        Rango probable (95 %): de <strong>{{ pct(intervalo.inferior, 3, true) }}</strong> a
        <strong>{{ pct(intervalo.superior, 3, true) }}</strong> por operación; el promedio es {{ pct(intervalo.media, 3, true) }}.
        {{ intervalo.lectura }}
      </p>
    </div>

    <div class="panel">
      <h3>Cómo se decide</h3>
      <div class="reglas">
        <div>
          <h4>¿Hay ganancias?</h4>
          <p>Si el bot va en pérdida no hay nada que retirar. Lo que toca es preguntarse si vale la pena seguir.</p>
        </div>
        <div>
          <h4>¿Pueden ser suerte?</h4>
          <p>
            Con menos de 20 operaciones cerradas, una racha buena puede ser azar. Por eso se recomienda asegurar una parte.
          </p>
        </div>
        <div>
          <h4>¿Hay ventaja real?</h4>
          <p>
            El rango probable de la rentabilidad por operación (intervalo de confianza del 95 %) lo dice.
            Si todo el rango es positivo, hay evidencia de ventaja. Si es negativo, la ganancia tiende a perderse.
            Si incluye el cero, todavía no se sabe.
          </p>
        </div>
        <div>
          <h4>¿Se está devolviendo lo ganado?</h4>
          <p>
            Si el bot ya devolvió más de la mitad de su mejor ganancia, es una señal de que el mercado dejó
            de favorecer la estrategia.
          </p>
        </div>
      </div>
      <p class="nota contexto">
        Contexto del modelo: en la evaluación de 2026, con comisiones y deslizamiento, ninguna estrategia basada en el
        modelo fue rentable. El modelo anticipa movimientos fuertes mejor que el azar, pero no la dirección con
        suficiente ventaja para cubrir costos de ≈ 0,3 % por operación.
      </p>
    </div>
  </section>
</template>

<style scoped>
.subtitulo { margin-top: 1rem; }
.veredicto { display: grid; gap: 0.9rem; border-width: 1px 1px 1px 6px; padding: clamp(1.25rem, 3vw, 2rem); }
.veredicto.sube { border-left-color: var(--sube); }
.veredicto.baja { border-left-color: var(--baja); }
.veredicto.accion { border-left-color: var(--accion); }
.veredicto.neutro { border-left-color: var(--texto-suave); }
.titulo { font-size: clamp(1.8rem, 4vw, 2.6rem); font-weight: 800; }
.veredicto.sube .titulo { color: var(--sube); }
.veredicto.baja .titulo { color: var(--baja); }
.veredicto.accion .titulo { color: var(--accion); }
.razones { margin: 0; padding-left: 1.2rem; display: grid; gap: 0.4rem; max-width: 75ch; }
.reglas { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1.25rem 2rem; }
.reglas h4 { font-family: var(--letra-titulo); font-weight: 600; margin: 0 0 0.3rem; font-size: 1rem; }
.reglas p { font-size: 0.93rem; color: var(--texto-suave); }
.intervalo { padding: 1.5rem 0 0.25rem; }
.eje { position: relative; height: 2.2rem; border-radius: 999px; background: linear-gradient(90deg, rgba(248,113,113,0.12), transparent 50%, rgba(52,211,153,0.12)); }
.cero { position: absolute; left: 50%; top: -0.6rem; bottom: -0.6rem; width: 2px; background: var(--texto); }
.cero span { position: absolute; bottom: calc(100% + 0.2rem); left: 50%; transform: translateX(-50%); font-size: 0.8rem; color: var(--texto-suave); white-space: nowrap; }
.rango { position: absolute; top: 0.55rem; height: 1.1rem; border-radius: 999px; background: var(--texto-suave); }
.rango.baja { background: var(--baja); }
.rango.sube { background: var(--sube); }
.punto { position: absolute; top: 50%; width: 0.9rem; height: 0.9rem; border-radius: 50%; background: var(--texto); border: 2px solid var(--fondo); transform: translate(-50%, -50%); }
.extremos { display: flex; justify-content: space-between; font-size: 0.82rem; color: var(--texto-suave); margin-top: 0.4rem; }
.contexto { margin-top: 1.25rem; padding-top: 1rem; border-top: 1px solid var(--linea); }
</style>
