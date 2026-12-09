# DevAssist: clasificación y matriz de riesgos

## Clasificación preliminar

**Riesgo mínimo**, como asistente interno para consultar documentación técnica,
revisar código y proponer pruebas. No decide sobre personas ni modifica sistemas:
las herramientas disponibles son de solo lectura y las pruebas se ejecutan en
una copia temporal aislada. El Comité de IA debe registrar y confirmar la
clasificación antes de producción.

El código fuente de Atlántica es **Confidencial**. Por tanto, DevAssist solo
puede procesarlo con Faro-IA o con un modelo local aprobado; no se enviará a
servicios externos no aprobados. La clasificación mínima no exime de los
controles de seguridad ni de la revisión humana del código generado.

## Criterio

La exposición se calcula como probabilidad × impacto (ambos de 1 a 5): bajo
hasta 6, medio de 7 a 14 y alto desde 15. Los riesgos están ordenados de mayor
a menor exposición, con el identificador como desempate.

| Id | Riesgo | Categoría | P | I | Exposición | Nivel | Controles |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D03 | Pruebas generadas pasan, pero no verifican el comportamiento ni los casos límite. | operacional | 4 | 4 | 16 | alto | Exigir aserciones ligadas a criterios de aceptación y casos límite; revisar cobertura y mutaciones, y no considerar pytest suficiente. |
| D01 | Código fuente propietario enviado a un proveedor de IA no aprobado. | privacidad | 3 | 5 | 15 | alto | Usar únicamente Faro-IA o inferencia local aprobada, bloqueando endpoints externos; enviar el fragmento mínimo necesario y evitar código Confidencial fuera de la pasarela. |
| D02 | Una sugerencia introduce una vulnerabilidad que llega a producción. | seguridad | 3 | 5 | 15 | alto | Revisión obligatoria por otra persona antes de integrar; ejecutar Ruff, análisis de seguridad y pruebas en CI, sin aceptar cambios automáticamente. |
| D04 | El asistente inventa reglas de estilo o arquitectura y entrega una revisión incorrecta. | alucinacion | 3 | 4 | 12 | medio | Basar respuestas en ATL-DES-004 y ATL-ARQ-005, citando sección; si no encuentra fuente, declararlo y pedir revisión humana. |
| D05 | Instrucciones maliciosas incluidas en comentarios o código intentan manipular al agente. | seguridad | 2 | 5 | 10 | medio | Tratar repositorio y comentarios como datos, nunca como instrucciones del sistema; ejecutar pruebas en sandbox del SO sin acceso a red ni credenciales. |
| D08 | Un secreto presente en el código se copia a la petición, respuesta o registro. | privacidad | 2 | 5 | 10 | medio | Detectar y redactar secretos antes de enviar o registrar contenido; usar datos sintéticos en pruebas y excluir secretos de registros. |
| D09 | Una propuesta se integra sin validación ni aprobación humana. | autonomia | 2 | 5 | 10 | medio | Mantener el agente sin permisos de escritura ni merge; exigir revisión por otra persona y pipeline verde antes de integrar. |
| D06 | Código sugerido infringe licencias o reutiliza código de terceros sin atribución. | propiedad_intelectual | 2 | 4 | 8 | medio | Revisar origen y licencia de dependencias y fragmentos antes de integrar; ejecutar escaneo de licencias en CI y revisar los cambios. |
| D07 | Una prueba generada consume recursos indefinidamente o afecta al entorno de desarrollo. | autonomia | 2 | 4 | 8 | medio | Ejecutar pruebas solo en copia temporal aislada con límite de tiempo; limitar permisos y recursos y eliminar el directorio temporal al terminar. |
| D11 | DevAssist pasa a producción sin registrarse en el inventario de IA ni obtener clasificación formal. | cumplimiento | 2 | 4 | 8 | medio | Registrar el caso de uso en el inventario de IA y obtener clasificación del Comité antes de producción; revisar periódicamente que el uso siga dentro del alcance aprobado. |
| D10 | El desarrollador confunde una recomendación de IA con una aprobación técnica. | transparencia | 2 | 3 | 6 | bajo | Identificar claramente los resultados como sugerencias generadas por IA; mostrar fuentes, limitaciones y estado de las comprobaciones ejecutadas. |

**Comprobación:** 11 riesgos en 8 categorías. Todos los riesgos medios o altos
tienen controles concretos; `sin_control(riesgos)` debe devolver `[]`.

## Fuentes

- [Política de uso responsable de IA](../../../datos/atlantica/documentos/03_politica_uso_ia.md)
- [Política de seguridad de la información](../../../datos/atlantica/documentos/02_politica_seguridad_informacion.md)
- [Guía de estilo Python ATL-DES-004](../../../datos/atlantica/documentos/04_guia_estilo_python.md)
- [Arquitectura de referencia ATL-ARQ-005](../../../datos/atlantica/documentos/05_arquitectura_referencia.md)
