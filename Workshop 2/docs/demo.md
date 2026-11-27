# Guion de demostración — producto final

1. Abre `./bin/spin_network` (o compila y ejecuta el target Release en Code::Blocks).
2. Pulsa `2`: muestra 100 vértices, 261 aristas y una red en movimiento. Señala los parámetros, tiempo de física y FPS.
3. Pausa con Space. Selecciona un nodo y fíjalo con P; reanuda y observa la fijación.
4. Arrastra un nodo desde su borde y suéltalo. No debe saltar hacia el puntero.
5. Con A agrega un nodo dentro del lienzo. Con C conecta origen y destino. Repite una arista y prueba un lazo: se rechazan.
6. Pausa y selecciona una arista por su punto medio; pulsa F. V y E aumentan en uno, β₀, β₁ y χ se conservan.
7. Pulsa Left: restaura la arista original. Right: restaura el refinamiento.
8. Haz undo y agrega otra conexión/nodo: redo deja de estar disponible porque se descartó el futuro.
9. Elimina un nodo con Delete y muestra el retiro de sus aristas incidentes.
10. Con H oculta/muestra el panel; con Z encuadra; con R reinicia posiciones sin modificar topología.
11. Ejecuta `bin/test_history`, `bin/test_metrics` y `bin/test_final` para mostrar evidencia C++ automatizada. Los tests se ejecutan sin pantalla.
12. Muestra el informe, las estructuras propias y las limitaciones registradas de validación gráfica/fugas en el entorno restringido.

## Prueba de ventana automatizada

Desde un terminal con escritorio: `./bin/spin_network --smoke-test`. Renderiza 120 frames, guarda `docs/screenshots/workshop2-sfml.png`, verifica pausa, parámetros, refinamiento, undo/redo, ocultación de panel y cierre. Está preparada, pero no pudo ejecutarse dentro del sandbox por bloqueo X11.

## Explicación académica

La red usa fuerzas de visualización, no gravedad cuántica real. Las caras aparentes no son parte del modelo. El refinamiento subdivide una arista de un grafo 1D y no se llama movimiento Pachner. El historial usa una lista doble propia y copia profunda; no guarda frames físicos.
