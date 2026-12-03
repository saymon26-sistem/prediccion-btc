// Resultados fijos del modelamiento 05 (prueba enero–octubre 2026, horas con y sin alerta del modelo).
// No los entrega la API: si el modelo se vuelve a evaluar, se actualizan aquí.
export const DIRECCION = {
  rocSubida: 0.660,                // ROC-AUC del modelo para subidas fuertes (su objetivo)
  rocBajada: 0.632,                // ... para bajadas fuertes, que nunca vio como clase positiva
  rocMovimiento: 0.674,            // ... para movimientos fuertes en cualquier dirección
  subidasConAlerta: 20.8,          // % de horas seguidas de una subida fuerte (normal: 13,6 %)
  subidasNormal: 13.6,
  bajadasConAlerta: 19.8,          // % de horas seguidas de una bajada fuerte (normal: 13,9 %)
  bajadasNormal: 13.9,
  alcistasConAlerta: 51.2,         // % de los movimientos fuertes tras una alerta que fueron al alza
  alcistasNormal: 49.5,
  retornoConAlerta: 0.004,         // retorno medio a 4 h tras una alerta, en %
};

// Filtro de costos del bot (modelamiento 07): solo compra si el movimiento esperado supera k veces el costo
// total de la operación. Debe coincidir con FACTOR_FILTRO_COSTOS (config/parametros.py) o FILTRO_COSTOS_K.
export const FILTRO_COSTOS_K = 3;
