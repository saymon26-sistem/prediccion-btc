<script setup>
import { computed } from "vue";
import { almacen } from "../almacen";
import { fechaUTC, pct, usd } from "../formato";

const c = computed(() => almacen.estado.configuracion);
const ETAPAS = [
  ["Datos", "51.104 velas horarias de BTC/USDT (2021 – octubre 2026) descargadas de Binance Public Data, verificadas y limpiadas."],
  ["Exploración", "Retornos no normales, volatilidad que se agrupa y revierte a su media, estacionalidad por hora y día."],
  ["Objetivo", "Subida mayor a una desviación esperada en 4 h: ≈ 13 % de casos, estable todos los años (desbalance 1:6,5)."],
  ["Modelado", "Partición temporal, selección de variables, búsqueda con validación cruzada temporal y regla de un error estándar contra el sobreajuste."],
  ["Evaluación", "F1, significancia por bootstrap, calibración de probabilidades y simulación con costos reales."],
  ["Despliegue", "API propia en FastAPI, interfaz en Vue, bot simulado en vivo, avisos por Telegram y contenedor Docker."],
];
</script>

<template>
  <section class="seccion">
    <div class="intro">
      <h2>Sobre el proyecto</h2>
      <p class="suave">
        Proyecto de Análisis de Datos de Ingeniería de Sistemas, Fundación Universitaria Los Libertadores.
        Autor: Simon Hurtado, Hurtado Systems.
      </p>
    </div>

    <ol class="etapas">
      <li v-for="([nombre, texto], i) in ETAPAS" :key="nombre" class="panel">
        <span class="paso cifra">{{ i + 1 }}</span>
        <h3>{{ nombre }}</h3>
        <p class="suave">{{ texto }}</p>
      </li>
    </ol>

    <div class="dos-columnas">
      <div class="panel">
        <h3>Limitaciones que no dependen del modelo</h3>
        <ul class="lista">
          <li>La señal es débil porque el mercado es casi eficiente: un modelo más complejo solo sobreajusta.</li>
          <li>Los costos de operar (≈ 0,3 % por operación) superan la ventaja estadística del modelo.</li>
          <li>El modelo es un indicador de probabilidad, no una estrategia rentable por sí sola.</li>
        </ul>
      </div>
      <div class="panel">
        <h3>Configuración de esta instancia</h3>
        <dl class="datos">
          <dt>Inicio del bot</dt><dd>{{ fechaUTC(c.bot_inicio) }}</dd>
          <dt>Capital simulado</dt><dd>{{ usd(c.saldo_inicial, 0) }}</dd>
          <dt>Uso por operación</dt><dd>{{ pct(c.fraccion_operacion * 100, 0) }} del efectivo</dd>
          <dt>Costos por lado</dt><dd>{{ pct(c.comision * 100, 1) }} + {{ pct(c.deslizamiento * 100, 2) }}</dd>
          <dt>Avisos por Telegram</dt><dd>{{ almacen.estado.telegram_activo ? "Activos" : "No configurados" }}</dd>
          <dt>Fuente de datos</dt><dd>{{ c.fuente_datos === "binance" ? "Binance en vivo" : "Archivo local (modo prueba)" }}</dd>
        </dl>
      </div>
    </div>
  </section>
</template>

<style scoped>
.intro { display: grid; gap: 0.5rem; }
.etapas { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: var(--espacio); }
.etapas li { display: grid; gap: 0.4rem; align-content: start; }
.paso { font-size: 2rem; font-weight: 800; color: var(--accion); line-height: 1; }
.etapas p { font-size: 0.93rem; }
.lista { margin: 0; padding-left: 1.2rem; display: grid; gap: 0.5rem; }
.datos { display: grid; grid-template-columns: auto 1fr; gap: 0.5rem 1.5rem; margin: 0; }
.datos dt { color: var(--texto-suave); }
.datos dd { margin: 0; }
</style>
