# Revisión intermedia · DevAssist (8 minutos)

> Sesión 7 · Equipo 1. Guion de la presentación presencial.

## Antes de empezar (preparación, fuera del tiempo)

```bash
python -m rag.ingesta        # debe decir trozos_indexados: 0 (índice al día)
python -m rag.consultar "calentamiento"   # carga el modelo para que la demo no espere
```

## 1. El RAG funcionando en directo (3 min)

**Qué contar:** índice de las 5 fuentes del ADR-002, con ingesta incremental. Al ejecutarla otra vez, no se recalcula nada. Si se modifica la guía, solo se reindexan sus 9 trozos. Si se borra un documento, sus trozos salen del índice.

**Pregunta con respuesta:**

```bash
python -m rag.consultar "¿Cuántas aprobaciones necesita una merge request?"
```

Respuesta esperada: «Una merge request necesita una aprobación de otra persona del equipo y el pipeline en verde [1]», con el fragmento `[1] 04_guia_estilo_python.md › 7. Control de versiones y revisión`.

**Pregunta sin respuesta:**

```bash
python -m rag.consultar "¿Qué versión de Node.js usamos en los proyectos de frontend?"
```

Respuesta esperada: «No consta en la documentación.»

Si queda tiempo, P18 («¿Cuántos días a la semana puedo teletrabajar?»): también responde «No consta», porque la política de teletrabajo está fuera del ámbito de DevAssist.

## 2. Checklist de calidad (2,5 min)

De [`checklist_rag.md`](checklist_rag.md):

| Criterio | Valor | Umbral | ¿Cumple? |
| --- | ---: | ---: | --- |
| Recuperación (fuente entre las 3 primeras) | 1,000 | ≥ 0,90 | Sí |
| Abstención sin fuente | 1,000 | 1,00 | Sí |
| Cita correcta | 0,929 | ≥ 0,80 | Sí |
| Cobertura | 0,677 | ≥ 0,60 | Sí |

**Mensajes clave:**

- Con el prompt de referencia, la cita correcta solo llegaba a 0,14: el modelo responde bien pero no cita. Nuestro prompt, con una cita obligatoria por frase y un ejemplo, la sube a 0,93.
- **Lo que no cumple:**
  - dos abstenciones falsas por vocabulario: «coma flotante» frente a `float` y «solicitud de integración» frente a «merge request»;
  - una fecha equivocada (P10, «7 de enero»), que las métricas agregadas no detectan.
- La recuperación no es el problema: lo es la generación con un modelo de 3B.

## 3. Ficha de patrón del agente (2,5 min)

De [`ficha_patron_agente.md`](ficha_patron_agente.md): enseñar el diagrama.

- **Enrutador + agente ReAct.**
  - Las dudas van por un workflow RAG fijo: más barato y ya cumple el checklist.
  - La revisión, las pruebas y las tarifas van por el agente, porque el número de pasos depende de lo que encuentra (`import *` → otro fichero; prueba que falla → corregir y volver a ejecutar).
- Todas las herramientas son de solo lectura. La excepción con matiz es `ejecutar_pruebas`, que ejecuta código generado: pedimos confirmación antes de la primera ejecución.
- **Puntos humanos:** ejecutar pruebas, peticiones ambiguas, discrepancias entre `calc` y las reglas de negocio, y la merge request, que siempre aprueba otra persona.

## Preguntas que nos pueden hacer

| Pregunta | Respuesta corta |
| --- | --- |
| ¿Por qué no un agente para todo? | Para una duda, el bucle solo añade llamadas y latencia. El RAG directo ya cumple. |
| ¿Por qué no un workflow para las pruebas? | Un workflow fijo no puede expresar «corrige y vuelve a ejecutar hasta que pase» con un número de pasos variable. |
| ¿Cómo sabéis que la cita es correcta? | Hoy la medimos a nivel de documento. P10 muestra que no basta. Pasaremos a medirla por sección. |
