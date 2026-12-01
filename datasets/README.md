# Datos de CyberRisk Intelligence

La entrega reproducible usa **CISA KEV 2026.11.30**, con 1 810 registros, y **FIRST EPSS del 1 de diciembre de 2026**, con 416 103 puntuaciones del modelo `v2026.06.15`. La unión por CVE devolvió 1 810 coincidencias. El archivo [manifest.json](manifest.json) registra fuentes, fechas, recuentos y SHA-256.

| Archivo | Uso |
|---|---|
| `raw/cisa-kev.json` | Copia intacta del catálogo del repositorio oficial de CISA |
| `processed/kev.csv` | Proyección del catálogo incluida en el modo público de Streamlit |
| `raw/epss-scores.csv.gz` | Descarga local regenerable desde el archivo diario de FIRST |
| `processed/kev_epss.csv` | Dataset analítico de 1 810 filas que consumen Streamlit y el entorno de pruebas |

CISA distribuye el catálogo con CC0 1.0. Los sitios de terceros enlazados conservan sus propias condiciones. El proyecto EPSS permite el uso público de sus puntuaciones y pide atribución. `processed/kev_epss.csv` incluye el subconjunto de puntuaciones utilizado en el análisis KEV y lo atribuye al FIRST EPSS SIG y a Empirical Security. El archivo completo de 416 103 puntuaciones se recupera del archivo oficial fechado para reproducir el análisis. [Licencia de CISA](https://github.com/cisagov/kev-data/blob/develop/LICENSE) · [Condiciones de uso de puntuaciones EPSS](https://empiricalsec.github.io/epss-site/faq.html#can-i-use-this-in-my-commercial-product-what-licensing-limitations-exist) · [Datos de FIRST](https://www.first.org/epss/data)

La lámina CASO08 incluida en la copia local describe la correlación de fuentes con inventario. El repositorio carece de un dataset original de investigación y el manifiesto lo registra como `null`. El inventario, las cuentas y la auditoría se almacenan en PostgreSQL y quedan fuera de estos archivos públicos. Las entradas manuales del simulador se presentan como escenarios hipotéticos.

## Reproducir

```powershell
python datasets/build_dataset.py --verify
```

El comando lee la copia de CISA incluida y descarga el EPSS fechado si falta en `raw/`. Verifica los hashes de entrada y de salida contra el manifiesto. Para generar una captura nueva, usa `python datasets/build_dataset.py --kev-official-mirror --epss-date AAAA-MM-DD`. Este modo actualiza el manifiesto y los archivos de datos. Consulta el [diccionario de datos](DATA_DICTIONARY.md).

La verificación se repitió desde una clonación pública sin credenciales. El CSV publicado y el reconstruido coincidieron con el SHA-256 `4e897133e5a121e2ae97abf57f44b852b5b55c22015843f4229a033329eb1f37`. [CSV publicado](https://github.com/ErDavidGS/cyberrisk-intelligence/blob/main/datasets/processed/kev_epss.csv)
