// Comunicación con el backend: peticiones REST y canal en tiempo real (WebSocket con reconexión).

export async function obtener(ruta) {
  const respuesta = await fetch(`/api/${ruta}`);
  if (respuesta.status === 503) throw new Error((await respuesta.json()).detail);
  if (!respuesta.ok) throw new Error(`El servidor respondió ${respuesta.status} al pedir /api/${ruta}.`);
  return respuesta.json();
}

export function conectarTiempoReal(alRecibir, alCambiarConexion) {
  let espera = 1000;
  const conectar = () => {
    const protocolo = location.protocol === "https:" ? "wss" : "ws";
    const socket = new WebSocket(`${protocolo}://${location.host}/ws`);
    socket.onopen = () => {
      espera = 1000;
      alCambiarConexion(true);
    };
    socket.onmessage = (mensaje) => alRecibir(JSON.parse(mensaje.data));
    socket.onclose = () => {
      alCambiarConexion(false);
      setTimeout(conectar, espera);
      espera = Math.min(espera * 2, 30000);
    };
  };
  conectar();
}
