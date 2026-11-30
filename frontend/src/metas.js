// Metas de retiro de cada persona. Se guardan solo en su navegador (localStorage), sin cuentas ni servidor.
import { computed, reactive, watch } from "vue";
import { almacen } from "./almacen";

const CLAVE = "prediccion-btc:metas";

function leer() {
  try {
    const guardado = JSON.parse(localStorage.getItem(CLAVE));
    return Array.isArray(guardado?.lista) ? guardado : { lista: [], avisadas: [] };
  } catch {
    return { lista: [], avisadas: [] };
  }
}

export const metas = reactive(leer());

watch(metas, () => {
  try {
    localStorage.setItem(CLAVE, JSON.stringify(metas));
  } catch {
    // Navegación privada o almacenamiento lleno: las metas duran solo mientras la página esté abierta
  }
});

export function agregarMeta(nombre, monto) {
  metas.lista.push({ id: `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`, nombre: nombre.trim(), monto, apartada: null });
}

export function borrarMeta(id) {
  metas.lista = metas.lista.filter((m) => m.id !== id);
  metas.avisadas = metas.avisadas.filter((a) => a !== id);
}

export function moverMeta(id, paso) {
  const i = metas.lista.findIndex((m) => m.id === id);
  const j = i + paso;
  if (j < 0 || j >= metas.lista.length) return;
  [metas.lista[i], metas.lista[j]] = [metas.lista[j], metas.lista[i]];
}

// "Apartar" congela la meta como cumplida: su monto deja de contar para las demás aunque el bot pierda después.
export function apartarMeta(id) {
  const meta = metas.lista.find((m) => m.id === id);
  if (meta) meta.apartada = new Date().toISOString();
}

/**
 * Reparte la ganancia del bot entre las metas en orden de prioridad (la primera de la lista primero).
 * Las metas apartadas ya tienen su monto reservado; las demás se cubren con lo que queda libre.
 */
export const reparto = computed(() => {
  const ganancia = Math.max(0, almacen.asesor?.metricas.ganancia_total ?? 0);
  const apartado = metas.lista.filter((m) => m.apartada).reduce((suma, m) => suma + m.monto, 0);
  const disponible = Math.max(0, ganancia - apartado);
  let libre = disponible;
  const filas = metas.lista.map((meta) => {
    if (meta.apartada) return { ...meta, cubierto: meta.monto, estado: "apartada" };
    const cubierto = Math.min(meta.monto, libre);
    libre -= cubierto;
    return { ...meta, cubierto, estado: cubierto >= meta.monto ? "lista" : "pendiente" };
  });
  return { ganancia, apartado, disponible, filas };
});
