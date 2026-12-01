# Cambios de la versión de pruebas de carga

Conserva backend FastAPI, frontend React, esquema PostgreSQL, autenticación JWT/RBAC, auditoría, sincronización CISA KEV y EPSS FIRST, n8n, LangChain/Ollama, integración LangFlow y reportes.

## Nuevos entregables

- Cuatro planes JMeter .jmx (PostgreSQL JDBC; 10 módulos API; Radar crítico; auditoría y riesgo).
- Instalación reproducible de Apache JMeter 5.6.3 y driver pgJDBC 42.7.14.
- Ejecución automatizada desde PowerShell: carga sostenida con hilos solapados, 3 repeticiones, escalones y refinamiento binario del intervalo crítico.
- Análisis determinista de archivos JTL reales: errores, p50/p95/p99, pico de hilos activos, muestras por módulo, CSV, JSON, HTML blanco y Markdown.
- Apertura GUI en aspecto claro y captura de pantalla del JMeter real.
- Optimización de lectura del Radar: consultas en lotes KEV/EPSS, en vez de dos consultas adicionales por CVE.
- Corrección del instalador Windows: no utilizar `$pwd` como nombre de variable y conservar el `.env` si se reinstala.
- Pruebas automatizadas para archivos JMX, cálculo de N y acceso a Radar sin consultas N+1.

## Alcance de verificación

Las pruebas ejecutadas sobre el código en el entorno de entrega son las de pytest y validación estructural JMX/CSV. PostgreSQL real + Apache JMeter ejecutado a N hilos requiere que el usuario inicie su PC y genere las capturas y JTL. No se entregan cifras inventadas.
