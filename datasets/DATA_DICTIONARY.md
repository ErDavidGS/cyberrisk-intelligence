# Diccionario de datos

| Campo procesado | Tipo | Procedencia y tratamiento |
|---|---|---|
| `cve_id` | Texto | `cveID` de CISA y `cve` de FIRST. Clave de la unión con formato `CVE-AAAA-NNNN…` |
| `vendor` | Texto | `vendorProject` de CISA, conservado tal como aparece |
| `product` | Texto | `product` de CISA, conservado tal como aparece |
| `date_added` | Fecha ISO | `dateAdded`, fecha de incorporación al catálogo oficial |
| `kev` | 1 | Presencia en la versión del catálogo del manifiesto |
| `epss` | Decimal [0, 1] o vacío | Probabilidad publicada por FIRST para los próximos 30 días |
| `percentile` | Decimal [0, 1] o vacío | Fracción de CVE puntuadas con un valor EPSS igual o menor |
| `epss_date` | Fecha ISO o vacío | Fecha del encabezado oficial del archivo EPSS |

El procesamiento valida el formato de identificadores, recuento de CISA, columnas, intervalos de FIRST y unicidad de las claves de la unión. Guarda una fila por CVE KEV, ordenada por identificador. Cuando falta EPSS, sus tres columnas quedan vacías. CVSS, criticidad del activo y puntuación de riesgo requieren contexto del inventario o del simulador.
