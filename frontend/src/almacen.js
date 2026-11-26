// Estado compartido de la aplicación. Se actualiza al cargar y con cada evento en tiempo real.
import { reactive } from "vue";
import { conectarTiempoReal, obtener } from "./api";

export const almacen = reactive({
  ahora: Date.now(),
  estado: null,
  velas: [],
  bot: null,
  asesor: null,
  modelo: null,
  eventos: [],
  conectado: false,
  error: null,
});

const TIPOS_QUE_CAMBIAN_DATOS = new Set(["analisis", "senal", "compra", "venta"]);
let recarga = null;

export async function cargarTodo() {
  try {
    const [estado, velas, bot, asesor, modelo, eventos] = await Promise.all([
      obtener("estado"), obtener("velas?horas=168"), obtener("bot"),
      obtener("asesor"), obtener("modelo"), obtener("eventos?limite=300"),
    ]);
    Object.assign(almacen, { estado, velas, bot, asesor, modelo, eventos, error: null });
  } catch (error) {
    almacen.error = `${error.message} La página lo vuelve a intentar sola.`;
    setTimeout(cargarTodo, 5000);
  }
}

function recargarPronto() {
  clearTimeout(recarga);
  recarga = setTimeout(cargarTodo, 800);   // agrupa varios eventos de la misma vela en una sola recarga
}

setInterval(() => (almacen.ahora = Date.now()), 1000);

export function iniciarTiempoReal() {
  conectarTiempoReal(
    (mensaje) => {
      if (mensaje.tipo === "precio") {
        if (almacen.estado) almacen.estado.precio = mensaje.precio;
        return;
      }
      if (mensaje.tipo === "historial") return;
      almacen.eventos.unshift({ ...mensaje, nuevo: true });
      if (TIPOS_QUE_CAMBIAN_DATOS.has(mensaje.tipo)) recargarPronto();
    },
    (conectado) => (almacen.conectado = conectado),
  );
}
