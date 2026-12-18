# Informe de revisión de código · $ruta

| Dato | Valor | Fuente |
| --- | --- | --- |
| Fichero revisado | `$ruta` ($lineas_codigo líneas, $num_funciones funciones) | [F1] |
| Huella del fichero | `$huella_fichero` | [F1] |
| Normativa aplicada | Guía de estilo de Python $version_guia | [F2] |
| Incumplimientos | $total_incumplimientos | [F3] [F4] |
| Pruebas de caracterización | $total_pruebas ($resumen_pruebas) | [F5] |
| Fecha de generación | $fecha | pipeline |
| Modelo de redacción | `$modelo` | pipeline |
| Huella del prompt de redacción | `$huella_prompt` | pipeline |

> Documento generado por el pipeline documental de DevAssist. Las tablas, cifras, líneas y resultados los calcula el código a partir de las herramientas; los párrafos marcados como redacción los escribe el modelo y no aportan datos nuevos. Requiere revisión humana antes de abrir la merge request (ATL-DES-004 §7).

## 1. Resumen

<!-- redaccion:resumen -->
$redaccion_resumen
<!-- /redaccion -->

## 2. Cumplimiento por sección de la guía

| Sección de ATL-DES-004 | Incumplimientos | Estado | Fuente |
| --- | --- | --- | --- |
$tabla_secciones

## 3. Incumplimientos detectados

$tabla_incumplimientos

<!-- redaccion:incumplimientos -->
$redaccion_incumplimientos
<!-- /redaccion -->

## 4. Pruebas propuestas y resultado

$tabla_pruebas

**Resultado de `ejecutar_pruebas`:** $estado_pruebas · `$resumen_pruebas` [F5]

<!-- redaccion:pruebas -->
$redaccion_pruebas
<!-- /redaccion -->

<details><summary>Código de las pruebas ($total_pruebas)</summary>

```python
$codigo_pruebas
```

</details>

## 5. Propuesta de refactorización

$tabla_cambios

<!-- redaccion:refactorizacion -->
$redaccion_refactorizacion
<!-- /redaccion -->

**Orden de commits propuesto (Conventional Commits, ATL-DES-004 §7):**

$commits

## 6. Fuentes

$lista_fuentes
