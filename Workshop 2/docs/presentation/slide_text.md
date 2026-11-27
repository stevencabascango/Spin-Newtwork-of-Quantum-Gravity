<!-- Slide number: 1 -->

WORKSHOP 2
Spin Network
Laboratory

Editar una red y recuperar
sus estados anteriores.

Dairon Steven Cabascango Erazo
C++17 + SFML 2.6

Construir
comparar
volver
Repositorio del proyecto
Grafo dinámico docente. Fuerzas para organizar el dibujo.

### Notes:
Objetivo: presentar un laboratorio docente de grafos dinámicos. Las fuerzas sólo organizan la visualización; no se simula gravedad cuántica. Explicar en unos 30 segundos el paso del avance a una edición reversible. Fuentes: README.md y docs/project-summary.txt.

<!-- Slide number: 2 -->

WORKSHOP 2
02 / 06
Datos, historial e interfaz

Datos
Historial
Interfaz
Hash + listas de
aristas
Lista doble de
estados
Eventos y dibujo
SFML
Buscar vértices por ID.
Recuperar versiones de la
red.
Editar y observar los
cambios.

Buscar, recuperar y dibujar son tareas distintas.
Por qué
Probar la lógica sin abrir la ventana.
Para qué
Spin Network Laboratory · C++17 + SFML

### Notes:
Fuentes: include/Core/QuantumGraph.hpp; include/DataStructures/HashTable.hpp; include/DataStructures/SinglyLinkedList.hpp; include/History/StateHistory.hpp; include/Application/SimulationController.hpp. El hash permite localizar vértices por ID. Cada vértice conserva su lista de aristas. La lista doble almacena estados y el controlador coordina edición, física e interfaz. La prueba ui verifica los botones sin crear una ventana; no equivale a validación gráfica.

<!-- Slide number: 3 -->

WORKSHOP 2
03 / 06
Guardar un estado permite volver
Una copia del grafo
por edición topológica.

bool undo() {
    if (!history_.undo()) return false;
    restore();
    return true;
}

G0
G1
G2
estado elegido
SimulationController.hpp · undo()

La copia profunda mantiene intacto cada estado anterior.
Por qué
Deshacer, rehacer y crear una rama nueva.
Para qué
Spin Network Laboratory · C++17 + SFML

### Notes:
Fragmento real de include/Application/SimulationController.hpp, método undo(). Sólo cambia el formato de espacios y saltos de línea. history_.undo() retrocede el cursor y restore() restaura el grafo y sus parámetros. StateHistory.hpp usa DoublyLinkedList<TopologicalState>; cada estado posee su grafo. No se guardan todos los fotogramas: se registran las ediciones topológicas. Una edición después de undo elimina la rama futura. Límite: 100 estados, incluido el inicial.

<!-- Slide number: 4 -->

WORKSHOP 2
04 / 06
Refinar sin cambiar los ciclos

refinar
→

Antes: 3 nodos, 3 aristas
Después: 4 nodos, 4 aristas

if (!graph.refineEdge(edge->first, edge->second, nextId_))
    return false;
Por qué: aumenta el detalle sin introducir ciclos nuevos.
Para qué: transformar la red y comprobar que sus invariantes se conservan.
Spin Network Laboratory · C++17 + SFML

### Notes:
Fuente: include/Core/QuantumGraph.hpp, método refineEdge(); include/Application/SimulationController.hpp, método refineSelected(); include/Core/GraphMetrics.hpp y tests/test_metrics.cpp. El dibujo muestra la subdivisión de una arista de un triángulo: 3/3 pasa a 4/4. Se añade un vértice y una arista lógica. Se conservan componentes, ciclos y Euler. Es refinamiento de un grafo unidimensional; no es un movimiento Pachner 3D. El fragmento mostrado conserva la comprobación del retorno de refineEdge().

<!-- Slide number: 5 -->

WORKSHOP 2
05 / 06
La demostración recorre el cambio completo

Editar
Refinar
Volver
1
2
3
A: agregar
C: conectar
Seleccionar arista
F: refinar
←: deshacer
→: rehacer

Cada edición debe verse y poder revertirse.
Por qué
Comparar la red antes y después de una operación.
Para qué
Demo sugerida: pausar · editar · refinar · deshacer · rehacer

### Notes:
Fuentes: docs/demo.md y src/Graphics/InputController.cpp. Antes de empezar, pausar con Space para seleccionar con facilidad. 1) A agrega un vértice y C conecta. 2) Seleccionar una arista y F refina. 3) Left deshace y Right rehace. Mostrar en el panel que los ciclos y Euler se conservan. La dinámica es artificial y no representa gravedad cuántica. La aplicación SFML requiere un escritorio operativo; la prueba gráfica no se completó en el entorno restringido.

<!-- Slide number: 6 -->

WORKSHOP 2
06 / 06
Qué quedó comprobado

8 / 8
Node
suites C++ aprobadas
pruebas web aprobadas
Se comprobaron estados, refinamiento, métricas y controles.

Por validar fuera de este entorno: ventana SFML, fugas y Windows.
Repositorio del proyecto
Spin Network Laboratory · C++17 + SFML

### Notes:
Fuentes de evidencia: docs/verification.json y docs/verification-logs/. Las ocho suites son core, physics, interaction, doubly_list, history, metrics, final y ui. Las pruebas ui no abren una ventana. Node valida la demo JavaScript por separado. No confundir esos resultados con validación visual nativa o con ausencia de fugas. Windows, la ventana SFML y LeakSanitizer permanecen pendientes o bloqueados según el registro. Registro leído por el generador: 2026-11-27T15:13:28+00:00.