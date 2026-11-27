# Spin Network Laboratory — producto final

**Simulador dinámico de redes topológicas en C++17 y SFML 2.6.**

Integrante: **Dairon Steven Cabascango Erazo**.
Repositorio: [Spin-Newtwork-of-Quantum-Gravity](https://github.com/stevencabascango/Spin-Newtwork-of-Quantum-Gravity).
Los datos de autoría se conservan en `project.json`.

Sistema inspirado en redes de espín para construir, visualizar, modificar y analizar grafos dinámicos mediante estructuras propias, integración numérica e invariantes combinatorios. Las fuerzas son artificiales de visualización; no se simula gravedad cuántica.

## Workshop 2 en GitHub

Esta carpeta contiene los fuentes, pruebas, recursos y documentación del producto final.
El informe está en [docs/report/workshop2.pdf](docs/report/workshop2.pdf) y la presentación
en [docs/presentation/](docs/presentation/). La demo web está en [site/dist/](site/dist/).
Workshop 1 conserva su carpeta propia en la raíz del repositorio.

Los ejecutables se compilan localmente. GitHub no incluye binarios, SDK SFML ni ZIP de entrega.
Para compilar instala SFML 2.6.x o usa la descarga opcional verificada de tools/fetch_sfml.sh.
Las comprobaciones ejecutadas y los bloqueos están en docs/verification.json.

## Componentes implementados

- Lista simplemente enlazada propia con `unique_ptr`, API completa, iteradores y copia profunda.
- Hash FNV-1a de 64 bits, encadenamiento, factor de carga ≤ 0.75, rehash transaccional y regla de cinco. Los movimientos son noexcept para el hash predeterminado y dejan la fuente reutilizable.
- Grafo simple no dirigido: IDs, dos adyacencias por arista lógica, validaciones y eliminación de aristas incidentes.
- Fuerzas elásticas, repulsión regularizada y Velocity Verlet con amortiguamiento separado, paso fijo de 1/120 s.
- SFML: dibujo, IDs, herramientas, arrastre sin salto, fijación, pausa, parámetros, cámara y HUD.
- **DoublyLinkedList** propia: siguiente propietario, anterior observador, cursor bidireccional y eliminación de estados futuros.
- **StateHistory**: hasta 100 snapshots con copias profundas del grafo, parámetros, siguiente ID y descripción. Undo/redo, ramificación y límite comprobados.
- **GraphMetrics**: V, E, β₀, β₁, χ y grado medio; validación independiente de adyacencias y suma de grados.
- **Refinamiento local**: `u-v → u-w-v`, ΔV=ΔE=1, conserva componentes, ciclos y Euler. Conserva espín/rigidez y divide la longitud natural.
- Siete suites C++ de núcleo/estructuras/física/historial/invariantes/flujo final y una suite de botones SFML sin pantalla. La demo web complementaria tiene pruebas Node independientes.

## Compilar y ejecutar

Linux/WSL con GCC C++17 y SFML **2.6.x**:

```sh
./tools/build.sh
./bin/spin_network
```

Si tu distribución ofrece SFML 3, usa las dependencias locales opcionales para Linux x86_64:

```sh
./tools/fetch_sfml.sh
./tools/build.sh
./bin/spin_network
```

El script descarga paquetes fijados de Ubuntu, verifica sus hashes y los extrae en `.deps/`; no instala paquetes globales. También admite `SNL_SFML_ROOT=/ruta/a/sfml ./tools/build.sh`. El binario requiere un escritorio X11 y bibliotecas OpenGL, X11 y FreeType del sistema.

Para repetir las comprobaciones y guardar los resultados:

```sh
python3 tools/verify.py --sanitizers
```

El registro queda en `docs/verification.json`, con las salidas completas en `docs/verification-logs/`. La opción `--native-window` añade la prueba de ventana y captura cuando se ejecuta en un escritorio. `--cmake` comprueba también CMake/CTest si están instalados. Un bloqueo del entorno se registra como tal; no se presenta como una prueba superada.

CMake:

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build
ctest --test-dir build --output-on-failure
./build/spin_network
```

Con el SDK local agrega `-DCMAKE_PREFIX_PATH="$PWD/.deps/sfml/usr"` al configurar. Para ejecutar ese build usa `LD_LIBRARY_PATH="$PWD/.deps/sfml/usr/lib/x86_64-linux-gnu" ./build/spin_network`.

Sin pantalla/SFML: `./tools/build.sh --core-only` ejecuta las siete suites. Alternativamente usa CMake con `-DSNL_BUILD_DESKTOP=OFF`. Los programas `bin/test_final`, `bin/test_history` y `bin/test_metrics` demuestran el flujo final sin ventana. `bin/spin_console` conserva la consola auxiliar.

## Code::Blocks / Windows

Abre `SpinNetworkLaboratory.cbp`. Debug y Release compilan el producto final; los targets Tests, PhysicsTests, InteractionTests, DoublyListTests, HistoryTests, MetricsTests y FinalTests verifican sus componentes.

1. Usa un compilador compatible con C++17.
2. Instala SFML **2.6.x para MinGW**, con la misma arquitectura y versión de compilador de Code::Blocks. SFML 3 tiene otra API. Si el SDK no coincide, compila SFML con ese compilador.
3. Agrega `SFML/include` a Compiler search directories y `SFML/lib` a Linker search directories. El proyecto enlaza graphics/window/system.
4. Copia las DLL correspondientes junto al ejecutable; conserva `assets/fonts/` dentro del proyecto. Debug y Release enlazan las bibliotecas normales; no uses variantes `-d` sin configurar también sus DLL.
5. Build and Run (F9) y ejecuta los targets de pruebas.

Los binarios se generan localmente para el sistema utilizado. La compilación Windows/Code::Blocks aún debe comprobarse en ese equipo. Referencia: [SFML 2.6 y Code::Blocks](https://www.sfml-dev.org/tutorials/2.6/getting-started/code-blocks/).

## Controles finales

| Acción | Control |
|---|---|
| Seleccionar nodo o arista / arrastrar | `S`, mouse izquierdo |
| Agregar vértice en el puntero | `A`, o botón Agregar y clic |
| Conectar origen y destino | `C`, dos clics sobre nodos |
| Eliminar seleccionado | `Delete`; `D` y clic elimina bajo el puntero |
| Fijar / liberar vértice | `P` |
| Pausar / reanudar | `Space` |
| Reiniciar posiciones conservando topología y fijaciones | `R` |
| Undo / redo | `Left` / `Right`, o botones |
| Refinar arista seleccionada | `F`; sobre un nodo refina su primera arista incidente |
| Mostrar / ocultar HUD | `H` |
| Encuadrar con cámara sin cambiar el grafo | `Z` |
| Repulsión / rigidez / amortiguamiento | `Up–Down` / `[–]` / `,–.` |
| Longitud natural | `-` / `=`; escala proporcionalmente longitudes actuales |
| Redes de 20 / 100 nodos | `1` / `2` |
| Cerrar | `Esc` o control de ventana |

**Snapshots:** sólo cargar una red, agregar/eliminar un nodo/arista o refinar crea un estado. Física, arrastre, fijación y parámetros no crean estados. Undo restaura posiciones, velocidades, fijaciones y parámetros capturados en el snapshot topológico; no el último frame anterior. Una nueva edición tras undo elimina la rama futura. Cargar una red también es reversible.

El límite de 100 estados incluye el inicial. Con 20 ediciones después del inicial son posibles 20 undo y 20 redo. Al superar el límite se descarta el más antiguo.

## Pruebas e informes

- [Validación final](docs/validation.md): resultados ejecutados y límites concretos.
- [Arquitectura](docs/architecture.md): memoria, política de historial y complejidades.
- [Demostración al tutor](docs/demo.md).
- Informe final: `docs/report/workshop2.pdf` (8 páginas).

Los resultados de la entrega se documentan en `docs/verification.json` y `docs/validation.md`. La prueba `./bin/spin_network --smoke-test` verifica ventana, eventos y captura en un escritorio con X11. Los sanitizadores distinguen errores del programa de restricciones de ptrace. La validación de la ventana y de Windows se informa por separado de las pruebas del núcleo.

Para regenerar el informe y el paquete desde esta carpeta de trabajo:

```sh
python3 docs/report/build_final_report.py
python3 tools/render_report.py
python3 tools/package.py
```

La regeneración del PDF requiere PyMuPDF. En el entorno donde se preparó esta entrega está disponible con `~/.local/share/pdftools/bin/python tools/render_report.py`. El PDF terminado ya se incluye en el paquete. El empaquetador conserva la primera entrega, genera el manifiesto SHA-256 de la segunda y verifica la integridad del ZIP.

## Demo web

Abre `site/dist/index.html`, o ejecuta `python3 tools/preview.py` y visita http://localhost:8000. Es JavaScript independiente del núcleo C++, con edición, métricas, historial y refinamiento local. No sustituye la ventana SFML ni las pruebas C++. Sus cambios viven en memoria. La cámara no modifica posiciones del grafo.

El trabajo obligatorio de ambos workshops está implementado. Quedan fuera gravedad cuántica completa, Pachner 3D, homología simplicial general y GPU; el multithreading era opcional y no se utiliza.
