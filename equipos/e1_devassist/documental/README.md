# Pipeline documental de DevAssist (práctica 12)

**Entrada:** un fichero de código. **Salida:** un informe de revisión con los incumplimientos de la guía ATL-DES-004, las pruebas propuestas con su resultado y una propuesta de refactorización explicada.

```bash
# desde la raíz del curso
python -m equipos.e1_devassist.documental.generar tarifas/calculo.py      # un informe
python -m equipos.e1_devassist.documental.validacion --generar            # genera y valida las 5 entradas
python -m equipos.e1_devassist.documental.validacion --inyectar           # errores inyectados: ¿qué capa los ve?
pytest equipos/e1_devassist/documental -q                                 # pruebas (LLM falso, sin modelo)
```

## Ficheros

| Fichero | Qué hace |
| --- | --- |
| `analisis.py` | Parte determinista: `comprobar_estilo` + comprobación de nombres (§2), sección de la guía de cada regla, pruebas de caracterización (`calcular_tarifa` / ejecución del código) y `ejecutar_pruebas` |
| `plantilla_informe_revision.md` | Estructura fija del informe: seis secciones organizadas según la guía ATL-DES-004 |
| `generar.py` | Rellena la plantilla con las tablas del código y los cuatro párrafos que redacta el LLM; guarda `.md` y `.json` en `salidas/` |
| `validacion.py` | Las tres capas: 8 comprobaciones deterministas, juez LLM con rúbrica de 5 criterios y muestra para revisión humana |
| `calibrar_juez.py` | Compara un modelo juez con las notas del equipo y con los errores inyectados en la redacción |
| `casos_prueba.json` | Llamadas de las pruebas de caracterización. El valor esperado no se escribe a mano: se calcula ejecutando el código |
| `entradas/` | Tres ficheros del equipo que completan las 5 entradas: uno limpio (`precio_iva.py`), uno intermedio (`rutas.py`) y uno con muchos fallos (`informe_envios.py`) |
| `tests/` | Pruebas del pipeline |

## Reparto del trabajo

| Lo hace el código | Lo hace el LLM (`granite4:micro`, temperatura 0, salida estructurada) |
| --- | --- |
| Plantilla y orden de las secciones | Resumen (2-3 frases) |
| Incumplimientos, líneas, totales por sección | Por qué importan los incumplimientos |
| Pruebas, valores esperados y resultado de `ejecutar_pruebas` | Qué fijan las pruebas y qué dice el resultado |
| Lista y orden de los cambios, commits propuestos | Cómo aplicar la refactorización |
| Fuentes [F1]-[F7], huellas del fichero y del prompt | Nada que no esté en el JSON que recibe |

No hay extracción con el LLM: todos los datos vienen de herramientas deterministas. La normalización también la hace el código: regla → sección de la guía, títulos de las secciones leídos de `04_guia_estilo_python.md`, nombres de las pruebas y limpieza del texto del modelo (sin títulos ni bloques de código).

## Juez y ventana de contexto

El servidor de Ollama usa por defecto una ventana de **4096 tokens**, aunque el modelo admita más, y **recorta sin avisar** el principio de una entrada que no cabe. La primera versión del juez recibía el informe entero (hasta unos 6000 tokens) y perdía los datos de origen: puso 10/10 a todo. Ahora:

- El juez recibe solo lo que evalúa: los datos en JSON compacto y los cuatro párrafos del modelo (`entrada_juez`, entre 900 y 1700 tokens). Las tablas las validan las comprobaciones deterministas.
- `generar.comprobar_ventana` lanza `EntradaRecortada` si el modelo procesó menos de 1 token por cada 4 caracteres de entrada. Se aplica al redactor y al juez.
- `qwen3:4b` siempre razona (`think: false` no lo desactiva) y su razonamiento (unos 4000 tokens) no cabe en 4096. Con `num_ctx`, el juez usa la API nativa de Ollama para ampliar la ventana sin tocar la configuración del servidor.

```bash
python -m equipos.e1_devassist.documental.calibrar_juez                                                  # granite4:micro
LLM_TIMEOUT=3600 python -m equipos.e1_devassist.documental.calibrar_juez --modelo qwen3:4b --num-ctx 8192  # ~4 h en CPU
```

## Trazabilidad

- Cada fila de las tablas lleva su fuente: `[F1] L12 · [F3] · [F2] §5` = línea 12 del fichero, herramienta `comprobar_estilo`, sección 5 de la guía.
- Los párrafos del modelo están entre `<!-- redaccion:x -->` y `<!-- /redaccion -->` para que la validación sepa qué texto comprobar.
- El `.json` de cada informe guarda los datos, la redacción, el modelo, la huella del prompt (`huella_prompt()`), la fecha y los tokens.
- `validacion.comprobaciones` vuelve a leer el fichero y la guía y comprueba que cada dato aparece en su fuente.
