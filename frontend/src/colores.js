// Colores de los gráficos: se leen de las variables CSS de estilos.css para tener una sola fuente.
const estilo = getComputedStyle(document.documentElement);
const variable = (nombre) => estilo.getPropertyValue(`--${nombre}`).trim();

export const COLORES = {
  texto: variable("texto"),
  suave: variable("texto-suave"),
  linea: variable("linea"),
  dato: variable("dato"),
  accion: variable("accion"),
  sube: variable("sube"),
  baja: variable("baja"),
};

// Versión translúcida de un color hexadecimal (#rrggbb) para rellenos.
export const transparente = (hex, alfa) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  return `rgba(${r}, ${g}, ${b}, ${alfa})`;
};
