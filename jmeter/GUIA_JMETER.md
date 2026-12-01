# CyberRisk Intelligence: pruebas de carga con Apache JMeter

**Sistema evaluado:** FastAPI + React + PostgreSQL, con Radar KEV/EPSS.  
**Motor:** Apache JMeter 5.6.3 y controlador PostgreSQL pgJDBC.  
**Obligatorio para entrega:** capturas **reales** de la interfaz JMeter **con fondo claro**, más archivos JTL y una tabla de escalones (incluidos resultados intermedios).

> El ZIP contiene los planes, scripts y el mecanismo de captura. No contiene capturas de ejecuciones no efectuadas. El valor **N se calcula únicamente después de correr JMeter contra el sistema levantado**.

## A. Inicio desde cero (Windows PowerShell)

**1.** Descomprime el ZIP y entra a la carpeta raíz `cyberrisk-intelligence`.

**2.** Verifica que funcionen PostgreSQL y las aplicaciones: `tools\start_backend.ps1` y `tools\start_frontend.ps1` en terminales distintas. Comprueba `http://127.0.0.1:8000/health`, Swagger y el frontend.

**3.** Instala JMeter y el driver JDBC automáticamente desde Apache y pgJDBC (requiere Java y conexión a Internet):

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\instalar_jmeter.ps1
```

El script verifica el SHA-512 de JMeter y conserva Java/JMeter fuera del código fuente en `herramientas-jmeter/`. **No requiere Docker**. No introduzcas la contraseña de PostgreSQL en archivos JMX o el repositorio.

**4.** Abre la GUI JMeter en tema claro (en una terminal aparte):

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\abrir_jmeter_claro.ps1 -Tipo radar
```

La GUI muestra los planes de carga, el *Thread Group*, las solicitudes y los listeners "Resumen JMeter" e "Informe agregado". Para forzar fondo claro el script aplica el *Look and Feel* Metal. En algunas instalaciones también se puede seleccionar `Options > Look and Feel`.

## B. Prueba 1 — JMeter con base de datos PostgreSQL

Este plan usa la conexión JDBC directa **sin pasar por el frontend**, con consultas solo de lectura, suficientes para evidenciar la conexión a una base real:

- `DB01`: conectividad (`SELECT 1`).
- `DB02`: cantidad de activos.
- `DB03`: asociaciones CVE.
- `DB04`: unión activos + vulnerabilidades.
- `DB05`: alertas y tickets.

Para ejecutarlo en consola (modo **non-GUI**, recomendado para carga):

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\ejecutar_escalones.ps1 -Tipo jdbc -Niveles "5,10,25,50" -Repeticiones 3 -DuracionSegundos 45
```

Se pedirá de forma oculta la contraseña del usuario PostgreSQL. El archivo de propiedades temporal que la utiliza se elimina al salir; JMX no contiene claves. El pool JDBC por defecto admite 20 conexiones; **50 hilos no son 50 conexiones DB**, porque el pool administra la concurrencia. Para comparar sin saturar la configuración de PostgreSQL, ajusta `-MaxPoolJDBC 20` de forma documentada.

**Capturas obligatorias:** configuración de conexión JDBC sin contraseña visible; grupo de hilos con N; sampler SQL; informe agregado real con 0 % de errores (si el resultado de verdad lo muestra).

## C. Prueba 2 — JMeter contra los módulos de la aplicación

El plan `02_Modulos_API.jmx` cubre mediante HTTP real:

1. Dashboard ejecutivo.
2. Activos tecnológicos.
3. Inventario de vulnerabilidades.
4. Asociaciones CVE.
5. Radar KEV/EPSS.
6. Evolución de riesgos.
7. Alertas.
8. Tickets.
9. Bitácora de auditoría.
10. Incidentes.

Estas solicitudes son autorizadas por JWT y consultan PostgreSQL vía FastAPI; no ejecutan operaciones destructivas.

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\ejecutar_escalones.ps1 -Tipo modulos -Niveles "5,10,25,50" -Repeticiones 3 -DuracionSegundos 45
```

La herramienta te pedirá correo y contraseña para obtener un **token temporal**. La autenticación se ejecuta una vez antes de medir y se renueva fuera de las muestras si es necesario. Por tanto, los hilos representan **clientes virtuales** que reutilizan el token de la misma cuenta autorizada; no equivalen a personas con cuentas distintas. Para medir autenticación simultánea se requiere otra campaña independiente que respete el *rate limiting*.

## D. Prueba 3 — N máximo de usuarios concurrentes con 0 % de errores

**Módulo crítico:** lectura `/api/v1/radar?limit=200`. Este módulo concentra la evaluación y visualización KEV/EPSS. Se carga solo su **lectura**, evitando provocar miles de sincronizaciones con CISA/FIRST. Debe tener al menos una asociación activo–CVE para que la prueba no mida un endpoint vacío. A mayor representatividad del inventario, mejor validez de N.

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\ejecutar_escalones.ps1 -Tipo radar -Niveles "5,10,25,50,75,100,150,200,250,300,350,400,500" -Repeticiones 3 -DuracionSegundos 45 -RampaSegundos 5
```

**Qué hace automáticamente:**

1. Ejecuta cada escalón con N hilos virtuales, rampa de 5 segundos y actividad hasta completar 45 segundos. Esto permite solapamiento efectivo de hilos, a diferencia de una prueba de 2–3 iteraciones que podría acabar antes de iniciar a todos los hilos.
2. Guarda **tres archivos JTL por nivel N**, cada uno con cientos/miles de muestras. Conserva todos los intentos intermedios, no únicamente el primero y el último.
3. Calcula fallos, porcentaje de errores, latencia p50, p95, p99, hilos distintos observados, pico de concurrencia, resultados por sampler y número de repeticiones completas.
4. Detiene la escalera en el **primer N no conforme**.
5. Realiza automáticamente una **búsqueda intermedia por división del intervalo**, hasta llegar a un intervalo entre N conforme y N+1 no conforme, si se observó un primer fallo y existe N conforme. Puedes desactivar el refinamiento con `-SinRefinamiento`.
6. Genera `resultados_N.json`, `resumen_escalones.csv`, `resultados_por_modulo.csv`, `RESULTADO_N.md` e `informe_blanco.html` **a partir de los resultados obtenidos**.

**Criterio de conformidad para N:** en las 3 repeticiones deben aparecer **0 % de errores**, N nombres de hilos únicos observados, pico de hilos activos al menos N y cobertura de los samplers. El número N es el **máximo confirmado dentro de la campaña y ambiente medidos**. Si todos los escalones son conformes, el resultado se reporta **N ≥ máximo ensayado**, sin inventar un techo.

Ejemplo de procedimiento, **no de resultados**: si N=300 concluye con 0 % y N=350 tiene errores, el sistema **no** fija N=300 de inmediato; ejecuta 325, 312/337, etc. Las capturas deberán mostrar los números que efectivamente aparezcan, incluidos 300 y 350 si se ensayaron.

### Medir recursos físicos durante la prueba

Para reforzar que el sistema no muestra signos de saturación, en otra terminal deja ejecutándose un monitor de CPU, memoria y procesos durante la campaña:

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\monitorizar_recursos.ps1 -CadaSegundos 5 -DuracionSegundos 900
```

El archivo `jmeter/evidencias/recursos_*.csv` se rellena con mediciones obtenidas en esa PC. No se completan valores predeterminados. Es recomendable acompañarlo de capturas del Administrador de tareas y de consultas reales de PostgreSQL (`SELECT count(*) FROM pg_stat_activity WHERE datname = 'cyberrisk';`).

### Interpretación rigurosa

- Un hilo de JMeter representa un cliente virtual concurrente; no garantiza una petición de CPU simultánea cada milisegundo ni un usuario distinto autenticado.
- Cero errores en 45 segundos no garantiza estabilidad durante horas; registra p95, CPU, memoria, base de datos y conexiones activas.
- Las pruebas de API y PostgreSQL se ejecutan sobre el software y base reales de tu PC. Esta capacidad no se puede adivinar a partir de código o resultados locales de pytest.
- Realiza estas pruebas en un entorno autorizado, preferentemente con BD de ensayo. Evita provocar bloqueo de servicios usados por terceros.

## E. Capturas de pantalla obligatorias de JMeter **en fondo claro**

**Las capturas NO se obtienen mediante gráficos hechos por nosotros.** Debes realizar capturas genuinas de la aplicación JMeter, de los datos que salen después de la ejecución:

1. Ejecuta una campaña para crear JTL.
2. Abre JMeter en fondo claro para el plan `-Tipo radar` (o `jdbc`, `modulos`).
3. Selecciona el listener **"Resumen JMeter (cargar JTL real)"** y carga un archivo `N300_R1.jtl`, si ese escalón fue ejecutado. Luego ve a **"Informe agregado (cargar JTL real)"** y carga el mismo archivo. Si la importación duplica resultados, limpia el listener antes de cargar el siguiente JTL.
4. **Para cada nivel intermedio importante**, carga su JTL y toma captura donde se vea el módulo, el N y su `% Error`. Hazlo con varios N, especialmente el mayor con 0% y el siguiente no conforme. El nombre `N300_R1.jtl` corresponde al N efectivamente ejecutado, no a un número inventado.
5. Captura también la configuración JDBC, el *Thread Group* y la lista de módulos HTTP del plan.

Script de captura real, con unos segundos para situar JMeter en primer plano:

```powershell
powershell -ExecutionPolicy Bypass -File .\jmeter\tools\capturar_jmeter.ps1 -Etiqueta "Resumen_Radar" -N 300
```

Se guardará un PNG en `jmeter/evidencias/capturas/`. **No copies al informe una captura obtenida de otra persona u otro entorno** como si fuera tu ejecución. Repite el script con diferentes etiquetas/N. No muestres tokens, contraseñas o datos privados.

## F. Resultados que se entregan al docente

| Evidencia | Origen | Dónde queda |
|---|---|---|
| Plan JDBC | Configuración JMeter | `planes/01_PostgreSQL_JDBC.jmx` |
| Plan módulos | Configuración JMeter | `planes/02_Modulos_API.jmx` |
| Plan N crítico | Configuración JMeter | `planes/03_Radar_Critico_N.jmx` |
| Resultado por N | JMeter real, 3 repeticiones | `evidencias/radar_*/N*_R*.jtl` |
| Todos los N intermedios | Analizador de los JTL | `evidencias/radar_*/resumen_escalones.csv` |
| Cálculo N | JTL analizados | `evidencias/radar_*/RESULTADO_N.md` |
| Informe legible, blanco | JTL analizados | `evidencias/radar_*/informe_blanco.html` |
| Capturas en fondo claro | JMeter de tu computadora | `evidencias/capturas/*.png` |

El archivo `jmeter/evidencias/CHECKLIST_ENTREGA.md` contiene la lista de comprobación.

## G. Comprobaciones y problemas conocidos

- **401/403:** cuenta o token incorrectos, o usuario sin permiso al módulo. Usa una cuenta autorizada para los 10 módulos.
- **429 al iniciar sesión:** espera o reduce renovaciones de token. El login no forma parte de la carga del radar por diseño.
- **JDBC `ClassNotFoundException`:** controlador pgJDBC no instalado en `<JMETER_HOME>/lib` o requiere reiniciar JMeter.
- **JDBC `password authentication failed`:** contraseña PostgreSQL inválida; no es un fallo de rendimiento.
- **JMeter `Connection refused`:** FastAPI o PostgreSQL no están iniciados.
- **JMeter 200 pero no hay CVEs:** registra primero asociaciones activo–CVE y, cuando corresponda, sincroniza KEV/EPSS con fuentes oficiales.
- **El N depende del equipo:** los valores obtenidos en una PC no se extrapolan a otra; registra versión de SO, CPU, RAM, PostgreSQL y Python de la máquina evaluada.
- **El HTML reportado tiene resultados pero faltan capturas:** abre la GUI, importa JTL y ejecuta el script de captura; el HTML no reemplaza la pantalla de JMeter solicitada.

Referencias técnicas: <https://jmeter.apache.org/usermanual/get-started>, <https://jmeter.apache.org/usermanual/build-db-test-plan>, <https://jmeter.apache.org/usermanual/listeners.html>, <https://jdbc.postgresql.org/download/>.
