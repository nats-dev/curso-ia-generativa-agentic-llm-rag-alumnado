# Sesión 12. Soluciones del profesor

Consulta el [análisis de los ejercicios resueltos](../../sesion_12_documentacion/ANALISIS_12.md): qué hace cada pieza, qué devolvió el modelo real con las cuatro actas y qué fallos no detectan todavía las comprobaciones.

1. **Extracción de actas** (`s12_ej1_extraccion.py`). Acta en JSON validado con Pydantic, fechas normalizadas a ISO y avisos de trazabilidad.
2. **Generación documental controlada** (`s12_ej2_generacion.py`). Informe de estado con la plantilla de ATL-PMO-009: semáforos, cifras y riesgos los calcula el código y el LLM solo redacta el resumen.
3. **Validación del documento** (`s12_ej3_validacion.py`). Cuatro reglas deterministas, LLM como juez y muestra reproducible para revisión humana.

Desde la raíz del curso, ejecuta las 23 pruebas deterministas con `python -m pytest sesion_12_documentacion/tests -v`.
