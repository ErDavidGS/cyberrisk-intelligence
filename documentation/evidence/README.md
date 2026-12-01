# Evidencias de ejecución de CASO08

Las capturas de aplicación se tomaron en un esquema QA aislado con una cuenta y activos de demostración. Las vulnerabilidades y puntuaciones mostradas proceden del dataset público. Las evidencias incluyen resultados agregados, sin exportaciones de cuentas ni del inventario de Windows.

| Requisito o prueba | Evidencia |
|---|---|
| Login a 1366 × 768 | [Inicio de sesión en español](es-light-login.png) |
| Temas e idiomas | [Dashboard claro en español](es-light-dashboard.png) · [Dashboard oscuro en inglés](en-dark-dashboard.png) · [24 módulos en las cuatro combinaciones](interface-review.json) |
| Chat escrito | [Consulta y respuesta real del motor de reglas](en-light-chat-text.png) |
| Voz | Pruebas Vitest y Edge con dobles. Edge nativo está preparado para la comprobación física |
| Bitácora | [Eventos generados por el entorno QA](es-light-audit.png) |
| PostgreSQL | [Versión, migración y tabla de auditoría comprobadas](postgresql-local.json) |
| Neon Free | [TLS, migración, datos de demostración y conectividad de FastAPI](postgresql-neon.json) |
| FastAPI | [Swagger durante la ejecución local](fastapi-swagger.png) |
| Streamlit | [Analítica y CSV autorizados en QA](es-scientific-engine.png) |
| Dataset | [CSV analítico](../../datasets/processed/kev_epss.csv) · [Manifiesto de fuentes y hashes](../../datasets/manifest.json) |
| JMeter | [Reporte resumen nativo en fondo claro](jmeter-n25-r2.png) · [Agregados de JDBC, API y Radar con hashes JTL](jmeter-summary.json) |
| GitHub | [Fuente publicada](https://github.com/ErDavidGS/cyberrisk-intelligence) · [Reproducción del dataset desde una clonación pública](../../datasets/README.md) |
| URLs públicas de aplicación | Pendientes de despliegue y verificación externa |

La captura nativa de Apache JMeter 5.6.3 muestra las **1 506 muestras y 0,00 % de errores** de `N25_R2.jtl`. El resumen del Radar agrega tres repeticiones por escalón. **25 hilos** fue el mayor nivel ensayado con cero errores. El límite de capacidad queda sin determinar. Se conservaron los JTL e informes HTML originales en la copia de Windows.
