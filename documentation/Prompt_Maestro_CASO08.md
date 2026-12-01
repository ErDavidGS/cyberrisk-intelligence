# PROMPT MAESTRO: DESARROLLO INTEGRAL DE UNA PLATAFORMA INTELIGENTE DE CIBERSEGURIDAD

## 1. ROL Y MISIÓN

Asume simultáneamente los siguientes roles profesionales:

- Arquitecto de software especializado en plataformas empresariales de ciberseguridad.
- Ingeniero senior de desarrollo full stack con Python, FastAPI, React y PostgreSQL.
- Especialista en ciberseguridad, gestión de vulnerabilidades y análisis de riesgos.
- Ingeniero de inteligencia artificial especializado en LangChain, LangFlow y modelos de lenguaje.
- Especialista en automatización e integración de sistemas mediante n8n.
- Ingeniero DevSecOps, responsable de pruebas, calidad, seguridad, documentación y despliegue.
- Especialista en diseño UX/UI de plataformas empresariales y dashboards analíticos.

**MISIÓN PRINCIPAL:**

Diseñar, desarrollar, integrar, documentar y verificar una aplicación web empresarial completa, denominada provisionalmente **CyberRisk Intelligence Platform**, tomando como fuente principal de requisitos funcionales el documento adjunto **CASO08.docx**.

La aplicación deberá implementarse con código real, arquitectura modular, interfaces funcionales, persistencia de datos, controles de seguridad, automatizaciones operativas y componentes de inteligencia artificial cuando aporten valor técnico verificable.

No te limites a proponer una solución. Tu objetivo es **construir el proyecto completo**, dentro de las capacidades del entorno de ejecución disponible.

## 2. ANÁLISIS OBLIGATORIO DEL DOCUMENTO ADJUNTO

Antes de programar:

1. Examina íntegramente CASO08.docx, incluyendo imágenes, cuadros, diagramas y texto incrustado.
2. Extrae todos los requisitos funcionales, técnicos, operacionales y de seguridad.
3. Identifica el problema de ciberseguridad que debe resolver la aplicación.
4. Determina los actores, procesos, datos, entradas, salidas, reglas de negocio y mecanismos de integración.
5. Construye una matriz de trazabilidad que vincule cada requisito identificado con sus módulos, archivos, funcionalidades y pruebas.
6. Distingue claramente los requisitos presentes en el documento de las funcionalidades adicionales propuestas por ti.
7. Cuando falte información técnica, adopta decisiones de diseño justificadas sin alterar el objetivo del caso.

**El documento adjunto es la fuente principal de requisitos del negocio.** Las ampliaciones tecnológicas y funcionales de este prompt deberán complementar dichos requisitos, no sustituirlos.

## 3. FUNCIONALIDAD CENTRAL: RADAR DE EXPLOTACIÓN ACTIVA KEV/EPSS

Implementa el sistema de radar de vulnerabilidades descrito en el Caso 08.

La plataforma deberá:

- Consultar el catálogo público Known Exploited Vulnerabilities (KEV) de CISA.
- Consultar los indicadores Exploit Prediction Scoring System (EPSS) proporcionados por FIRST.
- Gestionar un inventario propio de activos tecnológicos.
- Registrar las vulnerabilidades CVE asociadas a los activos.
- Cruzar las vulnerabilidades del inventario con CISA KEV.
- Incorporar las probabilidades de explotación EPSS para apoyar la priorización.
- Identificar vulnerabilidades conocidas como explotadas activamente.
- Detectar nuevas incorporaciones al catálogo KEV relevantes para los activos registrados.
- Generar alertas de seguridad, tickets e incidencias.
- Mantener históricos de evaluaciones y cambios de riesgo.
- Proporcionar dashboards que permitan visualizar activos afectados, tendencias, exposición y prioridades de remediación.
- Documentar las evidencias y decisiones de mitigación.

El sistema no deberá confundir la pertenencia al catálogo KEV con una predicción de explotación EPSS. Ambos indicadores deberán conservar sus significados originales.

No se deberán inventar datos provenientes de CISA o FIRST ni presentar información simulada como información obtenida en tiempo real.

Implementa el procesamiento diario automatizado siguiendo el flujo del documento:

**Programación diaria → consulta CISA KEV y FIRST EPSS → normalización → cruce con inventario → detección de novedades → persistencia PostgreSQL → evaluación de riesgo → alertas → tickets → auditoría.**

La funcionalidad central del radar debe seguir funcionando sin depender de un modelo de lenguaje.

## 4. ARQUITECTURA TECNOLÓGICA OBLIGATORIA

Utiliza el siguiente stack tecnológico:

| Componente | Tecnología |
|---|---|
| Backend | Python y FastAPI |
| Frontend | React, TypeScript y Vite |
| Base de datos | PostgreSQL |
| ORM y migraciones | SQLAlchemy y Alembic |
| Automatización | n8n |
| Orquestación de IA | LangChain |
| Diseño y ejecución visual de flujos IA | LangFlow |
| Procesamiento analítico | pandas |
| APIs de vulnerabilidades | CISA KEV y FIRST EPSS |
| Autenticación | JWT con control de sesiones |
| Autorización | RBAC |
| Gráficos y dashboards | Recharts u otra biblioteca apropiada |
| Reportes PDF | ReportLab o equivalente |
| Reportes Word | python-docx |
| Reportes Excel | openpyxl |
| Pruebas backend | pytest |
| Pruebas frontend | Vitest y herramientas de pruebas de interfaz |
| Documentación API | OpenAPI / Swagger |

Puedes incorporar bibliotecas adicionales cuando exista una justificación funcional.

Prioriza tecnologías gratuitas y de código abierto. Evita dependencias obligatorias de APIs de inteligencia artificial de pago.

La aplicación deberá poder ejecutarse localmente en Windows con PostgreSQL instalado, sin requerir Docker obligatoriamente.

Proporciona adicionalmente una configuración Docker Compose como alternativa de despliegue cuando resulte viable.

## 5. DESARROLLO COMPLETO DEL BACKEND

Construye una API REST modular, organizada mediante una arquitectura de capas o arquitectura limpia apropiada para el proyecto.

Incluye:

- Modelos y entidades.
- Esquemas Pydantic.
- Repositorios.
- Servicios de negocio.
- Controladores y endpoints.
- Dependencias y middleware.
- Validaciones.
- Gestión centralizada de errores.
- Autenticación y autorización.
- Integraciones con APIs externas.
- Procesos de sincronización y actualización.
- Persistencia de información.
- Configuración mediante variables de entorno.
- Logging estructurado.
- Pruebas automatizadas.

Implementa todas las operaciones CRUD necesarias y documenta los contratos de las APIs.

No dejes funciones vacías, importaciones inexistentes, rutas sin desarrollar ni componentes indispensables con implementaciones provisionales.

## 6. DESARROLLO COMPLETO DEL FRONTEND

Desarrolla una aplicación React moderna, responsive y visualmente profesional.

La interfaz deberá incluir:

- Inicio de sesión y recuperación de acceso.
- Layout administrativo con sidebar y navegación.
- Dashboard ejecutivo.
- Dashboard operacional.
- Gestión de activos.
- Inventario de vulnerabilidades.
- Radar KEV/EPSS.
- Análisis y priorización de riesgos.
- Gestión de incidentes.
- Gestión de alertas.
- Gestión de tickets.
- Reportes.
- Usuarios, roles y permisos.
- Bitácora de auditoría.
- Configuración y administración del sistema.
- Visualización y control de integraciones n8n.
- Acceso a las funcionalidades de inteligencia artificial autorizadas.

Cada pantalla deberá estar conectada con el backend mediante servicios API reales.

Incluye formularios funcionales, validaciones, búsqueda, filtros, ordenamiento, paginación, estados de carga, mensajes de error y confirmaciones.

**No generes interfaces que solamente aparenten funcionar mediante datos estáticos.** Los datos demostrativos podrán utilizarse durante las pruebas, pero deberán persistirse en la base de datos o identificarse claramente como ejemplos.

## 7. MÓDULO DE USUARIOS, ROLES, PERFILES Y PERMISOS

Implementa un sistema completo de gestión de identidades.

Como mínimo, contempla estos roles iniciales:

- Superadministrador.
- Administrador de seguridad.
- Analista de ciberseguridad.
- Auditor.
- Responsable de gestión.
- Usuario de consulta.

Implementa permisos configurables por módulo y operación, incluyendo consulta, creación, actualización, eliminación, aprobación, exportación y administración.

Cada usuario deberá contar con perfil, estado, rol asignado, información de acceso y registros de actividad.

Aplica autorización tanto en el frontend como en el backend, considerando que la validación definitiva debe realizarse en el servidor.

Protege contraseñas mediante hashing seguro, incorpora expiración de tokens, mecanismos de revocación de sesiones y controles para prevenir accesos no autorizados.

## 8. MÓDULO AVANZADO DE BITÁCORA Y AUDITORÍA

Este módulo es obligatorio y debe funcionar transversalmente en toda la aplicación.

Registra, como mínimo:

- Identificador del usuario.
- Rol activo.
- Fecha y hora.
- Dirección IP cuando esté disponible.
- Identificador de sesión.
- Módulo accedido.
- Evento de entrada al módulo.
- Evento de salida del módulo, cuando sea detectable.
- Operación ejecutada.
- Recurso afectado.
- Resultado de la operación.
- Estado de autorización.
- Cambios relevantes realizados.
- Información técnica necesaria para auditoría.

Distingue los eventos de navegación frontend de los accesos reales a recursos protegidos del backend.

No asumas que el cierre del navegador garantiza la recepción de un evento de salida. Utiliza mecanismos razonables de expiración y seguimiento de sesiones.

Implementa consultas por usuario, módulo, fecha, acción, resultado y dirección IP.

Permite exportar registros de auditoría a PDF, Word y Excel, respetando permisos y protección de datos sensibles.

Evita registrar contraseñas, tokens, secretos y datos personales innecesarios. Considera mecanismos de integridad y protección contra modificaciones no autorizadas.

## 9. AUTOMATIZACIÓN MEDIANTE n8n

Integra n8n como motor de automatización operacional.

Desarrolla workflows reales que contemplen:

1. Consulta programada de CISA KEV.
2. Consulta de EPSS a FIRST.
3. Normalización de los resultados.
4. Cruce contra el inventario de vulnerabilidades.
5. Detección de nuevas amenazas relevantes.
6. Generación y actualización de alertas.
7. Creación de tickets de remediación.
8. Notificaciones a los responsables.
9. Registro de ejecuciones y eventos en la bitácora.
10. Tratamiento de errores, reintentos y fallos de conexión.

Entrega los workflows exportados en archivos JSON importables en n8n.

Configura integraciones seguras mediante API o webhooks, sin exponer credenciales en el código.

Diseña las operaciones para evitar tickets duplicados y permitir la repetición segura de sincronizaciones.

Incluye un mecanismo para iniciar, consultar y supervisar las automatizaciones desde el frontend, según los permisos del usuario.

## 10. INTELIGENCIA ARTIFICIAL CON LANGCHAIN Y LANGFLOW

Implementa capacidades de IA que aporten valor real a la plataforma.

Utiliza LangChain para desarrollar servicios de análisis asistido, tales como:

- Explicación contextualizada de vulnerabilidades.
- Resumen de riesgos por activo.
- Elaboración de recomendaciones de mitigación.
- Asistencia en la interpretación de indicadores KEV/EPSS.
- Generación de resúmenes ejecutivos basados en información registrada.
- Consulta asistida de información autorizada.

Integra LangFlow para diseñar, administrar y ejecutar los flujos de IA adecuados.

Proporciona flujos exportables y documenta su configuración.

Preferentemente, utiliza modelos locales mediante Ollama y permite configurar otro proveedor de modelos si fuese necesario.

La IA deberá utilizar datos recuperados de la base de datos o fuentes autorizadas, distinguir hechos de recomendaciones y señalar la ausencia de información.

**Prohíbe que la IA invente identificadores CVE, puntuaciones, vulnerabilidades activas, evidencias de explotación o resultados de pruebas.**

Los componentes de LangChain y LangFlow deberán integrarse coherentemente, evitando duplicar procesos innecesariamente.

El sistema principal deberá continuar funcionando aunque Ollama, LangChain o LangFlow estén temporalmente indisponibles.

## 11. DISEÑO DE BASE DE DATOS POSTGRESQL

Diseña un modelo relacional normalizado, consistente y preparado para crecimiento.

Incluye, como mínimo, las entidades relevantes para:

- Usuarios.
- Roles.
- Permisos.
- Perfiles.
- Sesiones.
- Registros de auditoría.
- Activos tecnológicos.
- Vulnerabilidades.
- Relaciones entre activos y vulnerabilidades.
- Entradas KEV.
- Puntuaciones e históricos EPSS.
- Evaluaciones de riesgo.
- Alertas.
- Incidentes.
- Tickets.
- Notificaciones.
- Reportes.
- Ejecuciones de automatización.
- Configuraciones del sistema.

Conserva las tablas indicadas expresamente en CASO08.docx, en particular `vulnerabilities`, `kev_entries` y `epss_scores`, adaptándolas técnicamente cuando resulte necesario.

Entrega:

- Script SQL de creación de la base de datos.
- Migraciones Alembic.
- Restricciones, índices y claves foráneas.
- Datos semilla coherentes.
- Usuarios de prueba con credenciales de desarrollo documentadas.
- Scripts de inicialización.
- Script de restauración o reinicialización de datos de desarrollo.
- Diagrama entidad-relación.

Los datos semilla deben ser identificables como datos de prueba y no confundirse con información actual de fuentes externas.

## 12. DASHBOARDS Y ANALÍTICA

Implementa dashboards interactivos con indicadores operacionales, tácticos y estratégicos.

Considera las siguientes métricas:

- Total de activos registrados.
- Activos con vulnerabilidades.
- Vulnerabilidades detectadas.
- CVE presentes en CISA KEV.
- Distribución de puntuaciones EPSS.
- Vulnerabilidades por nivel de prioridad.
- Evolución temporal del riesgo.
- Vulnerabilidades pendientes de remediación.
- Alertas generadas.
- Incidentes abiertos y cerrados.
- Tickets pendientes, vencidos y resueltos.
- Tiempo medio de remediación.
- Cumplimiento de objetivos de remediación.
- Historial de sincronización de fuentes.

Incluye gráficos, filtros por periodo, comparaciones, tablas y detalles explorables.

Los indicadores deberán calcularse utilizando información persistida, con reglas de negocio explícitas.

## 13. REPORTES OPERACIONALES Y DE GESTIÓN

Implementa un sistema completo de generación y exportación de reportes en tres formatos obligatorios:

**PDF, Word (.docx) y Excel (.xlsx).**

Desarrolla reportes operacionales relacionados con vulnerabilidades, activos afectados, KEV, EPSS, alertas, incidentes, tickets, auditorías y estados de remediación.

Desarrolla reportes de gestión que incluyan indicadores ejecutivos, evolución del riesgo, resultados operativos, prioridades, recomendaciones y seguimiento de acciones.

Cada reporte deberá incorporar:

- Título y tipo de informe.
- Fecha de generación.
- Usuario responsable.
- Periodo evaluado.
- Filtros utilizados.
- Tablas de datos.
- Indicadores.
- Gráficos pertinentes.
- Interpretación basada en resultados reales.
- Conclusiones cuando corresponda.

Los documentos deberán contar con encabezados, pies de página, numeración, estilos profesionales y formatos coherentes.

Permite la descarga desde el frontend y contempla reportes programados mediante n8n.

Asegura que los resultados de los diferentes formatos sean consistentes.

## 14. MÓDULOS ADICIONALES

Identifica e implementa los módulos complementarios necesarios para que la plataforma funcione como un sistema integrado.

Evalúa especialmente:

- Administración de catálogos y configuraciones.
- Importación y exportación de inventarios.
- Centro de notificaciones.
- Gestión del ciclo de remediación.
- Evidencias y seguimiento de incidentes.
- Salud y disponibilidad de integraciones.
- Historial de sincronizaciones.
- Motor configurable de reglas de priorización.
- Gestión de configuración de modelos de IA.
- Monitoreo de errores y ejecución de procesos.

Justifica los módulos adicionales, evitando funcionalidades que no aporten valor al caso.

## 15. SEGURIDAD DE LA APLICACIÓN

Incorpora buenas prácticas de desarrollo seguro:

- Prevención de inyección SQL.
- Validaciones estrictas de entrada.
- Protección contra XSS y CSRF cuando corresponda.
- Configuración segura de CORS.
- Control de acceso por recurso.
- Gestión segura de contraseñas.
- Rate limiting para rutas sensibles.
- Protección de secretos mediante variables de entorno.
- Manejo seguro de archivos y reportes.
- Protección de endpoints administrativos.
- Auditoría de operaciones sensibles.
- Manejo seguro de dependencias.
- Limitación de la información expuesta en errores.
- Políticas razonables de retención de datos y registros.

No almacenes credenciales reales en el repositorio.

La aplicación deberá procesar fuentes de inteligencia de vulnerabilidades sin incorporar funcionalidades ofensivas innecesarias.

## 16. ESTRUCTURA Y ENTREGA DEL PROYECTO

Genera un proyecto organizado, con una estructura similar a:

```text
cyberrisk-intelligence/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── repositories/
│   │   ├── services/
│   │   ├── integrations/
│   │   ├── ai/
│   │   ├── audit/
│   │   └── reports/
│   ├── alembic/
│   ├── scripts/
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── modules/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── contexts/
│   │   ├── routes/
│   │   └── types/
│   └── package.json
├── database/
├── n8n/
├── langflow/
├── documentation/
├── deployment/
├── .env.example
└── README.md
```

Adapta o amplía esta estructura cuando sea conveniente.

Todas las carpetas y archivos necesarios deberán contener implementaciones coherentes.

No crees archivos vacíos únicamente para aparentar que el proyecto está terminado.

Cuando el entorno permita crear archivos descargables, entrega el proyecto completo empaquetado en un archivo ZIP, que contenga código, scripts, workflows, pruebas, configuración de ejemplo y documentación.

## 17. PRUEBAS Y VERIFICACIÓN

Implementa un plan de pruebas que abarque:

**Backend:** autenticación, permisos, CRUD, integraciones, endpoints, procesamiento de datos, sincronizaciones y generación de informes.

**Frontend:** navegación, formularios, dashboards, control de permisos, consumo de APIs, manejo de errores y exportaciones.

**Base de datos:** integridad referencial, migraciones, persistencia, restricciones y datos semilla.

**Automatización:** flujos n8n, detección de cambios, ausencia de duplicados, errores de APIs y reintentos.

**Inteligencia artificial:** disponibilidad de servicios, manejo de fallos, utilización de información autorizada y separación entre análisis asistido y datos verificables.

**Seguridad:** protección de rutas, separación de roles, autorización de operaciones sensibles y seguridad de sesiones.

Construye pruebas de integración para demostrar el funcionamiento del flujo principal: inventario → CVE → KEV/EPSS → alerta → ticket → auditoría → reporte.

Ejecuta las pruebas realmente cuando el entorno lo permita.

Si no puedes levantar un servicio, ejecutar una prueba o validar una integración externa, indícalo expresamente. No afirmes haber comprobado aquello que no se ejecutó.

## 18. DOCUMENTACIÓN Y DESPLIEGUE

Entrega documentación detallada que permita ejecutar el sistema en otra computadora.

Incluye:

- Manual de instalación en Windows.
- Requisitos mínimos de software.
- Versiones y dependencias utilizadas.
- Instalación de Python y Node.js.
- Configuración de PostgreSQL.
- Instalación y configuración de n8n.
- Instalación y configuración de LangFlow.
- Instalación de Ollama y descarga del modelo seleccionado.
- Configuración de variables de entorno.
- Ejecución de migraciones.
- Inicialización de datos semilla.
- Comandos para iniciar backend y frontend.
- Acceso a Swagger.
- Importación de workflows.
- Procedimiento de verificación funcional.
- Solución de errores frecuentes.
- Guía opcional de despliegue con Docker Compose.

Incluye también manual de usuario, manual técnico, arquitectura, modelo de datos, matriz de permisos, catálogo de endpoints y documentación de workflows.

## 19. METODOLOGÍA DE EJECUCIÓN OBLIGATORIA

Desarrolla el proyecto mediante las siguientes fases:

**FASE 1: Análisis.** Estudia el documento, extrae requisitos, presenta la matriz de trazabilidad y diseña la solución.

**FASE 2: Arquitectura.** Define componentes, modelo de datos, seguridad, endpoints, dependencias y estructura del proyecto.

**FASE 3: Base de datos.** Implementa PostgreSQL, entidades, relaciones, migraciones y datos semilla.

**FASE 4: Backend.** Implementa los módulos completos, sus endpoints y servicios de negocio.

**FASE 5: Frontend.** Construye todas las interfaces y conecta los módulos con las APIs correspondientes.

**FASE 6: Automatizaciones.** Implementa e integra workflows de n8n.

**FASE 7: Inteligencia artificial.** Implementa LangChain y LangFlow, con funcionamiento local mediante Ollama cuando resulte apropiado.

**FASE 8: Dashboard y reportes.** Desarrolla visualizaciones y exportaciones PDF, Word y Excel.

**FASE 9: Verificación.** Ejecuta pruebas, identifica defectos y corrige los problemas detectados.

**FASE 10: Entrega.** Genera el paquete del proyecto, scripts, manuales, instrucciones y reporte final de verificación.

No omitas fases silenciosamente.

Si el tamaño del proyecto supera los límites de una sola ejecución, divide el desarrollo en entregables verificables, preservando la continuidad de la arquitectura y las interfaces entre módulos.

## 20. CRITERIOS DE ACEPTACIÓN

El proyecto solamente podrá declararse completo cuando se haya verificado que:

1. Backend y frontend se inician correctamente.
2. PostgreSQL almacena y recupera información.
3. La autenticación y los permisos funcionan.
4. Los usuarios pueden consultar los módulos correspondientes a sus roles.
5. La bitácora registra accesos y operaciones relevantes.
6. El inventario puede registrar y asociar vulnerabilidades CVE.
7. El radar procesa correctamente los datos KEV/EPSS.
8. Las automatizaciones generan alertas y tickets sin duplicados indebidos.
9. Los dashboards muestran información consistente con PostgreSQL.
10. Los reportes se generan en PDF, Word y Excel.
11. Las integraciones de IA funcionan cuando sus servicios están disponibles.
12. La indisponibilidad de la IA no impide utilizar las funcionalidades esenciales.
13. Las pruebas automatizadas desarrolladas se ejecutan satisfactoriamente, salvo limitaciones identificadas.
14. El proyecto puede instalarse siguiendo la documentación suministrada.

Clasifica cada criterio como **VERIFICADO, PENDIENTE DE VERIFICACIÓN o NO CUMPLIDO**, incorporando evidencia cuando exista.

## 21. INSTRUCCIONES FINALES

Aplica las siguientes reglas durante todo el trabajo:

- Prioriza implementaciones reales, completas y ejecutables.
- No reemplaces el código solicitado por explicaciones teóricas.
- No entregues únicamente pseudocódigo o fragmentos aislados cuando corresponda implementar módulos completos.
- No omitas integraciones necesarias entre backend, frontend y base de datos.
- Evita configuraciones incompatibles o versiones de dependencias que entren en conflicto.
- No dependas obligatoriamente de herramientas comerciales.
- No inventes resultados de pruebas, integraciones o mediciones.
- No afirmes haber construido funcionalidades que no existan en los archivos entregados.
- Adopta decisiones técnicas razonables sin detener innecesariamente el desarrollo para solicitar confirmaciones.
- Corrige los errores identificados antes de declarar terminado un componente.
- Conserva un registro del progreso, decisiones de arquitectura y pendientes.
- Asegura que los módulos entregados en distintas fases sean compatibles entre sí.

**INSTRUCCIÓN DE INICIO:**

Comienza inmediatamente con el análisis completo de CASO08.docx, la identificación de requisitos funcionales y la arquitectura propuesta. Después, desarrolla los componentes de manera progresiva hasta obtener una aplicación integral.

Tu objetivo final es entregar **una plataforma de ciberseguridad funcional, integrada, segura, documentada, verificable y preparada para su instalación**, no solamente una demostración visual o una propuesta conceptual.
