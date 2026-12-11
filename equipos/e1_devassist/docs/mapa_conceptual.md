# Mapa conceptual de la inteligencia artificial

**Equipo 1 · Reto R1 · DevAssist**

Las flechas continuas indican «contiene a» (relación de inclusión) o «se concreta en» (tipo de modelo o ejemplo). Las flechas discontinuas señalan los hitos históricos y cómo se conecta nuestro reto con otras ramas.

```mermaid
graph TD
    %% ===== Niveles anidados =====
    IA["Inteligencia artificial"]
    SIM["IA simbólica: reglas y búsqueda"]
    ML["Machine learning: aprende de datos"]
    DL["Deep learning: redes neuronales profundas"]
    GEN["IA generativa: crea contenido nuevo"]
    LLM["Modelos de lenguaje grandes - LLM"]

    IA --> SIM
    IA --> ML
    ML --> DL
    DL --> GEN
    GEN --> LLM

    %% ===== Familias de machine learning =====
    ML --> SUP["Supervisado"]
    ML --> NOSUP["No supervisado"]
    ML --> RL["Por refuerzo"]

    %% ===== Tipos de modelo por familia =====
    SIM --> OPT["Optimización y búsqueda"]
    SIM --> REG_N["Sistemas de reglas"]
    SUP --> REGR["Regresión"]
    SUP --> CLAS["Clasificación"]
    SUP --> RECO["Recomendación"]
    NOSUP --> CLUS["Agrupamiento - clustering"]
    NOSUP --> ANOM["Detección de anomalías"]
    RL --> POL["Política de decisión"]
    DL --> VIS["Visión por computador"]
    DL --> PLN["Procesamiento del lenguaje"]
    GEN --> MULTI["Multimodal: texto e imagen"]
    LLM --> AGT["Agente: LLM + herramientas"]

    %% ===== Ejemplos de Atlántica =====
    REGR -.- EJ1(["Atlántica: prever los camiones diarios en Zaragoza"])
    CLUS -.- EJ2(["Atlántica: agrupar clientes por patrón de envíos"])
    POL -.- EJ3(["Atlántica: asignar muelles de carga en tiempo real"])
    OPT -.- EJ4(["Atlántica: ruta de 40 paradas con ventanas horarias"])
    VIS -.- EJ5(["Atlántica: leer matrículas en la barrera de Vigo"])

    %% ===== Hitos históricos =====
    H1{{"1956 · Dartmouth: nace el término IA"}} -.-> IA
    H2{{"1997 · Deep Blue: búsqueda y fuerza bruta"}} -.-> SIM
    H3{{"2016 · AlphaGo: refuerzo + redes profundas"}} -.-> RL
    H4{{"2012 · AlexNet: redes profundas con GPU"}} -.-> DL
    H5{{"2017 · Transformer: Attention Is All You Need"}} -.-> LLM
    H6{{"2022 · ChatGPT: la IA generativa llega al público"}} -.-> GEN

    %% ===== Nuestro reto =====
    RETO["R1 · DevAssist: asistente LLM con RAG y herramientas para el equipo de Desarrollo"]:::reto
    LLM --> RETO
    AGT --> RETO
    RETO -. "comprueba el estilo y calcula tarifas con código determinista" .-> REG_N

    classDef reto fill:#12A39A,color:#fff,stroke:#0b6e68,stroke-width:3px
    classDef hito fill:#FFF4D6,stroke:#C9A227,color:#333
    classDef ejemplo fill:#EEF2FF,stroke:#6B7BD6,color:#333
    class H1,H2,H3,H4,H5,H6 hito
    class EJ1,EJ2,EJ3,EJ4,EJ5 ejemplo
```

## Cómo leer el mapa

La inteligencia artificial es el paraguas que lo contiene todo. Una parte de ella se construye con reglas que escriben personas (la IA simbólica). Otra parte aprende de los datos (el machine learning), y dentro de esta está el deep learning, que usa redes neuronales profundas. Del deep learning nace la IA generativa, que no se limita a clasificar sino que crea contenido nuevo, y los LLM son su variante especializada en lenguaje y código. Cada nivel tiene sus tipos de modelo y un uso concreto en Atlántica: prever la demanda, agrupar clientes, asignar muelles o leer matrículas. DevAssist está en la parte más baja del árbol: es un agente basado en un LLM que consulta la guía de estilo y la arquitectura (RAG) y usa herramientas. Aun así, no lo resolvemos todo con IA generativa. El cumplimiento de la guía y el cálculo de tarifas los hace código determinista, porque es más barato, explicable y fiable. El LLM se reserva para lo que de verdad requiere lenguaje: explicar, revisar y proponer pruebas.
