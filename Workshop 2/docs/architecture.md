# Arquitectura final — Workshops 1 y 2

```mermaid
flowchart TD
    Desktop[DesktopApplication / SFML] --> Control[SimulationController]
    Desktop --> UI[InputController + GraphRenderer + HUD]
    Control --> Graph[QuantumGraph]
    Graph --> Hash[HashTable FNV-1a]
    Hash --> Vertex[QuantumVertex]
    Vertex --> Adjacency[SinglyLinkedList SpinEdge]
    Control --> Physics[ForceEngine + VerletIntegrator]
    Control --> History[StateHistory]
    History --> Double[DoublyLinkedList TopologicalState]
    Double --> Copies[Copias profundas de QuantumGraph]
    Control --> Metrics[GraphMetrics]
```

## Propiedad

Las cadenas de lista simple, lista doble y hash usan `unique_ptr` hacia delante. Cola, cursor y `previous` son observadores no propietarios. Cada estado posee su grafo completo: tabla, vértices y adyacencias independientes. Aristas y selección contienen IDs, no punteros a vértices. Los observadores de `findVertex` no se conservan tras rehash, eliminación, asignación o restauración.

Las cadenas se destruyen iterativamente. Lista doble y hash tienen copia y movimiento explícitos; los movimientos del hash predeterminado y grafo son noexcept. Un hash movido puede quedarse sin buckets; find/remove funcionan como tabla vacía y la siguiente inserción crea almacenamiento. La copia usa temporal e intercambio; rehash reconstruye transaccionalmente.

## Historial

`TopologicalState` contiene step, graph, PhysicsParameters, nextId y operation. `StateHistory` usa una lista doble con cursor; no un vector de snapshots. AppendAfterCurrent reserva el nuevo nodo antes de eliminar redo. Al llegar a 101 estados elimina la cabeza y conserva el nuevo estado como actual. Cada grafo guardado es una copia profunda.

Cargar configuración, agregar/eliminar nodo o arista y refinar producen snapshots. Física, arrastre, fijación, cámara, reinicio de posiciones y parámetros no lo hacen. La restauración copia el grafo del estado, restaura parámetros/nextId, limpia selección y conexión pendiente y reinicia el reloj. Por esa política, undo regresa al momento de la edición topológica, no necesariamente al último frame previo. Los estados contienen las fijaciones y geometría existentes al guardarse.

## Modelo y refinamiento

Grafo simple no dirigido: cada arista lógica posee dos registros recíprocos con el mismo ID; los contadores cuentan una sola arista. Los métodos validan masa/posición y parámetros de arista; rechazan lazos, duplicados y extremos inexistentes. Eliminar un vértice retira sus aristas incidentes.

`refineEdge(u,v,w)` crea una copia privada, elimina u-v, inserta w en el punto medio y agrega u-w y w-v. Las nuevas aristas conservan espín/rigidez y mitad de la longitud natural. Sólo al terminar se sustituye el grafo. ΔV=ΔE=1, componentes y ciclos se conservan; no es un movimiento Pachner tridimensional.

## Física y presentación

Repulsión directa regularizada O(V²), resortes por arista lógica y amortiguamiento mediante exp(-γΔt/(2m)) a ambos lados de Velocity Verlet. Paso fijo de 1/120 s y máximo de 12 pasos de recuperación tras una suspensión. Nodos fijos/arrastrados tienen velocidad cero. Arrastre conserva offset de agarre. Cámara Z sólo modifica la vista.

SFML 2.6 dibuja nodos, conexiones, IDs y el panel final: V/E, beta0, beta1, Euler, grado medio, seleccionado, parámetros, historial, FPS y tiempo por paso. H oculta el panel y amplía el lienzo. El controlador y los algoritmos son independientes de la ventana. Los botones del HUD también se prueban sin abrir pantalla.

## Invariantes y verificación

DFS calcula componentes C y β₀=C. β₁=E−V+C, χ=V−E, grado medio=2E/V (cero si V=0). Las métricas se recalculan al cambiar topología y al restaurar, sin repetir DFS en cada frame. `validateGraph` verifica independientemente suma de grados=2E, extremos existentes, ausencia de lazos/duplicados, parámetros recíprocos e IDs lógicos de arista únicos.

## Complejidades

| Operación | Costo esperado |
|---|---|
| Hash find/insert/remove | O(1), O(V) con cadenas patológicas; rehash incluye adyacencias |
| Lista pushBack; lista doble next/previous | O(1) |
| Lista simple find/remove | O(grado) |
| Copia/snapshot/restore de grafo | O(V+E) esperado |
| Crear S snapshots | O(S(V+E)) memoria; S≤100 |
| Borrar rama futura de K estados | O(K(V+E)) destrucción |
| Posición del cursor | O(S), S≤100 |
| Métricas DFS | O(V+E) esperado |
| Validación recíproca | O(V+E+Σgrado²) esperado |
| Paso Verlet | O(V²+E) esperado, dos evaluaciones de fuerzas |
| Refinamiento | O(V+E) esperado por copia transaccional |
| Renderizado | O(V+E) esperado |

La STL sirve como infraestructura (buckets, buffers, optional, ordenamiento), sin sustituir hash ni listas propias. El límite visual es 500 nodos; se comprobó estabilidad con 100. No se promete escala de millones de nodos.

## Entregas

Workshop 1 conserva el avance original de manera independiente. Workshop 2 incluye todo el código final. Ambos tienen fuentes, recursos, pruebas, informe y binarios Linux. La demo JavaScript es complementaria y no está conectada a SFML.
