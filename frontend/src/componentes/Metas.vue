<script setup>
// Metas de retiro: prioridades, progreso con la ganancia real del bot, apartar lo cumplido y avisos.
import { computed, ref, watch } from "vue";
import { almacen } from "../almacen";
import { fechaCorta, numero, usd } from "../formato";
import { agregarMeta, apartarMeta, borrarMeta, metas, moverMeta, reparto } from "../metas";

const nombre = ref("");
const monto = ref(null);
const aviso = ref("");
const permiso = ref("Notification" in window ? Notification.permission : "no-disponible");

function agregar() {
  if (!nombre.value.trim() || !(monto.value > 0)) return;
  agregarMeta(nombre.value, Number(monto.value));
  nombre.value = "";
  monto.value = null;
}

const ganancia = computed(() => almacen.asesor.metricas.ganancia_total);
const pendientes = computed(() => reparto.value.filas.filter((m) => m.estado !== "apartada"));
const listas = computed(() => reparto.value.filas.filter((m) => m.estado === "lista"));

const respuesta = computed(() => {
  const r = reparto.value;
  if (!r.filas.length) return { titulo: "Agrega una meta para saber cuándo retirar", detalle: "Por ejemplo: celular, ocio o ahorro para la casa. El orden de la lista es la prioridad." };
  if (listas.value.length) {
    const meta = listas.value[0];
    return { titulo: `Ya alcanza para ${meta.nombre}: aparta ${usd(meta.monto)}`, detalle: "Deja el resto de la ganancia trabajando para tus siguientes metas.", lista: true };
  }
  if (!pendientes.value.length) return { titulo: "Cumpliste todas tus metas", detalle: `Tienes ${usd(r.apartado)} apartados.`, lista: true };
  const siguiente = pendientes.value[0];
  const falta = siguiente.monto - siguiente.cubierto;
  if (ganancia.value <= 0) {
    return { titulo: "Todavía no: no hay ganancias que retirar",
      detalle: `El bot va en ${usd(ganancia.value)}. Tu siguiente meta es ${siguiente.nombre}: primero hay que recuperar la pérdida y luego ganar ${usd(siguiente.monto)}.` };
  }
  return { titulo: `Todavía no alcanza para ${siguiente.nombre}`, detalle: `Faltan ${usd(falta)} de ganancia.` };
});

// Aviso (en la página y del navegador) la primera vez que una meta queda lista para apartar
watch(listas, (lista) => {
  const nuevas = lista.filter((m) => !metas.avisadas.includes(m.id));
  if (!nuevas.length) return;
  metas.avisadas.push(...nuevas.map((m) => m.id));
  aviso.value = `Meta cumplida: ya alcanza para ${nuevas.map((m) => m.nombre).join(", ")}.`;
  if (permiso.value === "granted") new Notification("Predicción BTC · meta cumplida", { body: aviso.value });
}, { immediate: true });

async function activarAvisos() {
  permiso.value = await Notification.requestPermission();
}
</script>

<template>
  <div class="metas">
    <div class="panel respuesta" :class="{ lista: respuesta.lista }">
      <div class="texto">
        <p class="suave">¿Ya me alcanza para mis metas?</p>
        <h2>{{ respuesta.titulo }}</h2>
        <p>{{ respuesta.detalle }}</p>
      </div>
      <dl class="totales">
        <div><dt>Ganancia del bot</dt><dd class="cifra" :class="ganancia >= 0 ? '' : 'baja'">{{ usd(ganancia) }}</dd></div>
        <div><dt>Disponible para metas</dt><dd class="cifra">{{ usd(reparto.disponible) }}</dd></div>
        <div><dt>Apartado</dt><dd class="cifra">{{ usd(reparto.apartado) }}</dd></div>
        <div><dt>Metas cumplidas</dt><dd class="cifra">{{ reparto.filas.length - pendientes.length + listas.length }} de {{ reparto.filas.length }}</dd></div>
      </dl>
    </div>

    <p v-if="aviso" class="aviso" role="status">{{ aviso }}</p>

    <div class="cuerpo">
      <div class="lista-metas">
        <div class="encabezado">
          <h3>Mis metas</h3>
          <span class="nota">La primera es la más importante · se guardan en este navegador</span>
        </div>

        <article v-for="(meta, i) in reparto.filas" :key="meta.id" class="panel meta" :class="meta.estado">
          <div class="fila">
            <div class="nombre">
              <span class="prioridad">Prioridad {{ i + 1 }}</span>
              <strong>{{ meta.nombre }}</strong>
            </div>
            <div class="acciones">
              <span class="cifra">{{ numero(meta.cubierto, 0) }} / {{ usd(meta.monto, 0) }}</span>
              <button type="button" class="icono" :aria-label="`Subir la prioridad de ${meta.nombre}`" :disabled="i === 0"
                      @click="moverMeta(meta.id, -1)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 15 6-6 6 6" /></svg></button>
              <button type="button" class="icono" :aria-label="`Bajar la prioridad de ${meta.nombre}`" :disabled="i === reparto.filas.length - 1"
                      @click="moverMeta(meta.id, 1)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg></button>
              <button type="button" class="icono" :aria-label="`Borrar la meta ${meta.nombre}`"
                      @click="borrarMeta(meta.id)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13" /></svg></button>
            </div>
          </div>
          <div class="barra" role="progressbar" :aria-valuenow="meta.cubierto" aria-valuemin="0" :aria-valuemax="meta.monto"
               :aria-label="`Progreso de ${meta.nombre}`">
            <div :style="{ width: `${(meta.cubierto / meta.monto) * 100}%` }" />
          </div>
          <div class="fila">
            <span v-if="meta.estado === 'apartada'" class="nota">Apartada el {{ fechaCorta(meta.apartada) }}: ya no depende del bot.</span>
            <span v-else-if="meta.estado === 'lista'" class="nota">La ganancia ya la cubre.</span>
            <span v-else class="nota">Faltan {{ usd(meta.monto - meta.cubierto) }} de ganancia.</span>
            <button v-if="meta.estado === 'lista'" type="button" class="boton principal" @click="apartarMeta(meta.id)">Apartar {{ usd(meta.monto, 0) }}</button>
          </div>
        </article>

        <form class="nueva" @submit.prevent="agregar">
          <label>Nombre de la meta
            <input v-model="nombre" type="text" maxlength="40" placeholder="Ej.: celular, ocio, casa" required />
          </label>
          <label>Monto (USDT)
            <input v-model.number="monto" type="number" min="1" step="1" placeholder="100" required />
          </label>
          <button type="submit" class="boton principal">Agregar meta</button>
        </form>
      </div>

      <aside class="lateral">
        <div class="panel">
          <h3>Cómo funciona</h3>
          <ol class="pasos">
            <li>Si el bot va en pérdida, primero hay que recuperarla: ninguna meta avanza.</li>
            <li>Con ganancia, se cubre la meta de prioridad 1, luego la 2, y así.</li>
            <li>Cuando una meta queda cubierta, <strong>apártala</strong>: queda cumplida aunque el bot pierda después, y su monto deja de contar para las demás.</li>
          </ol>
        </div>
        <div class="panel">
          <h3>Avisos</h3>
          <p v-if="permiso === 'granted'" class="nota">Activados: te avisamos cuando una meta se cumpla mientras la página esté abierta.</p>
          <p v-else-if="permiso === 'denied'" class="nota">El navegador bloqueó los avisos. Puedes permitirlos en la configuración del sitio.</p>
          <p v-else-if="permiso === 'no-disponible'" class="nota">Este navegador no permite avisos; el mensaje aparecerá en la página.</p>
          <template v-else>
            <p class="nota">Recibe un aviso del navegador cuando una meta se cumpla.</p>
            <button type="button" class="boton" @click="activarAvisos">Activar avisos</button>
          </template>
        </div>
        <p class="nota">
          No proyectamos cuándo llegarás a una meta: con comisiones el modelo no es rentable y cualquier fecha sería
          engañosa. El dinero es simulado; apartar es una reserva en tus cuentas, no un retiro real.
        </p>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.metas { display: grid; gap: var(--espacio); }
.respuesta { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: 1.5rem; align-items: center; }
.respuesta.lista { border-color: var(--accion); }
.texto { display: grid; gap: 0.5rem; }
.texto h2 { font-size: clamp(1.6rem, 3.5vw, 2.4rem); font-weight: 800; }
.respuesta.lista h2 { color: var(--accion); }
.totales { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0.9rem 1rem; margin: 0; }
.totales dt { font-size: 0.82rem; color: var(--texto-suave); }
.totales dd { margin: 0; font-size: 1.3rem; font-weight: 600; }
.aviso { padding: 0.8rem 1rem; border-radius: var(--radio-panel); background: var(--accion-suave); border: 1px solid var(--accion); max-width: none; }

.cuerpo { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: var(--espacio); align-items: start; }
.lista-metas { display: grid; gap: 0.75rem; }
.encabezado { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 0.5rem; }
.meta { display: grid; gap: 0.6rem; padding: 1rem 1.15rem; }
.meta.lista { border-color: var(--accion); }
.fila { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 0.5rem; }
.nombre { display: flex; align-items: center; gap: 0.6rem; }
.nombre strong { font-size: 1.05rem; }
.prioridad { font-size: 0.75rem; font-weight: 600; border: 1px solid var(--linea); color: var(--texto-suave); border-radius: 999px; padding: 0.1rem 0.6rem; }
.meta:first-of-type .prioridad { border-color: var(--accion); color: var(--accion); }
.acciones { display: flex; align-items: center; gap: 0.1rem; }
.acciones .cifra { margin-right: 0.4rem; }
.icono { width: 40px; height: 40px; display: grid; place-items: center; background: none; border: 0; border-radius: 8px; color: var(--texto-suave); cursor: pointer; }
.icono:hover:not(:disabled) { color: var(--texto); background: var(--panel-claro); }
.icono:disabled { opacity: 0.3; cursor: default; }
.icono svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.barra { height: 10px; border-radius: 999px; background: var(--linea); overflow: hidden; }
.barra div { height: 100%; border-radius: 999px; background: var(--dato); transition: width 0.6s ease; }
.meta.apartada .barra div { background: var(--sube); }

.nueva { display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: flex-end; padding: 1rem 1.15rem; border: 1px dashed var(--linea); border-radius: var(--radio-panel); }
.nueva label { flex: 1 1 160px; display: grid; gap: 0.35rem; font-size: 0.85rem; color: var(--texto-suave); }
.nueva input {
  font: inherit; color: var(--texto); background: var(--fondo-hondo); border: 1px solid var(--linea);
  border-radius: 10px; padding: 0.6rem 0.75rem; min-height: 44px;
}
.nueva input:focus { border-color: var(--accion); outline: none; }
.boton.principal { background: var(--accion); color: var(--fondo); border-color: var(--accion); font-weight: 600; min-height: 44px; }

.lateral { display: grid; gap: 0.9rem; }
.pasos { margin: 0; padding-left: 1.2rem; display: grid; gap: 0.5rem; font-size: 0.92rem; }
.lateral .boton { margin-top: 0.6rem; }

@media (max-width: 900px) {
  .respuesta, .cuerpo { grid-template-columns: minmax(0, 1fr); }
}
</style>
