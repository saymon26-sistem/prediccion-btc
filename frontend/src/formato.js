// Formatos en español de Colombia; las fechas se muestran en hora de Bogotá.
const ZONA = "America/Bogota";

export const numero = (valor, decimales = 2) => {
  if (valor == null) return "—";
  const texto = Math.abs(valor).toLocaleString("es-CO", { minimumFractionDigits: decimales, maximumFractionDigits: decimales });
  return valor < 0 ? `−${texto}` : texto;
};

export const usd = (valor, decimales = 2) => (valor == null ? "—" : `${numero(valor, decimales)} USDT`);

export const pct = (valor, decimales = 1, conSigno = false) => {
  if (valor == null) return "—";
  const texto = `${Math.abs(valor).toLocaleString("es-CO", { minimumFractionDigits: decimales, maximumFractionDigits: decimales })} %`;
  if (!conSigno) return valor < 0 ? `−${texto}` : texto;
  return `${valor >= 0 ? "+" : "−"}${texto}`;
};

export const fechaHora = (iso) =>
  iso ? new Date(iso).toLocaleString("es-CO", { timeZone: ZONA, day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "—";

export const hora = (iso) =>
  new Date(iso).toLocaleTimeString("es-CO", { timeZone: ZONA, hour: "2-digit", minute: "2-digit" });

export const fechaCorta = (iso) =>
  new Date(iso).toLocaleDateString("es-CO", { timeZone: ZONA, day: "numeric", month: "short" });

// Fechas de configuración (como el inicio del bot) se guardan en UTC y se muestran tal cual.
export const fechaUTC = (iso) =>
  new Date(iso).toLocaleDateString("es-CO", { timeZone: "UTC", day: "numeric", month: "long", year: "numeric" });

export const fechaCortaUTC = (iso) =>
  new Date(iso).toLocaleDateString("es-CO", { timeZone: "UTC", day: "numeric", month: "short" });

export const tono = (valor) => (valor == null || valor === 0 ? "" : valor > 0 ? "sube" : "baja");

// Las velas se identifican por su hora de apertura; esta función da la hora en que cerraron.
export const cierreDeVela = (aperturaIso) => new Date(new Date(aperturaIso).getTime() + 3600e3).toISOString();
