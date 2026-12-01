# CHECKLIST PARA ENTREGAR JMETER AL DOCENTE

- [ ] Captura **real** en fondo claro: Apache JMeter abierto con el plan JDBC y configuración (`password` NO visible)
- [ ] Captura: JDBC Request con SELECT a tablas CyberRisk, y resultado cargado en el listener
- [ ] Captura: plan JMeter con 10 módulos de la aplicación
- [ ] Captura: solicitud HTTP del módulo crítico Radar KEV/EPSS
- [ ] Captura: configuración del grupo de hilos N, rampa y duración
- [ ] Capturas reales: varios N sucesivos de la escalera (incluyendo intentos intermedios)
- [ ] Capturas: último N con 0 % de error y primer nivel no conforme
- [ ] Archivos `N*_R*.jtl` correspondientes a 3 repeticiones por N
- [ ] `resumen_escalones.csv` e `informe_blanco.html` calculados sobre JTL reales
- [ ] `RESULTADO_N.md` con N confirmado o cota inferior N ≥ probado
- [ ] Registrar configuración física: CPU, RAM, sistema operativo, PostgreSQL y condiciones del experimento

No existe N predeterminado. No reemplace capturas reales de JMeter por imágenes fabricadas.
