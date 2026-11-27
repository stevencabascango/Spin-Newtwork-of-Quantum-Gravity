# Validación final del Workshop 2

Registro de ejecución: 2026-11-27T15:13:28+00:00.
Las comprobaciones completas se guardan en [verification.json](verification.json)
y sus salidas en `verification-logs/`.

| Comprobación | Estado real |
|---|---|
| Aplicación C++/SFML | passed |
| Ocho suites C++ | passed |
| Pruebas Node | passed |
| Sanitizadores y fugas | blocked |
| Ventana SFML | blocked |
| CMake/CTest | blocked |
| Windows/Code::Blocks | not_run |
| Fuentes estables durante las pruebas | passed |

La aplicación se reconstruyó desde las fuentes actuales. Pasaron las ocho suites:
core, physics, interaction, doubly_list, history, metrics, final y ui. La última
comprueba los botones sin abrir una ventana. También pasaron las pruebas Node
de la demo JavaScript independiente.

Las siete suites sin interfaz pasaron ASan/UBSan con `detect_leaks=0`.
LeakSanitizer no funciona bajo ptrace en este entorno; su intento y las ejecuciones
sin detección de fugas se conservan por separado. No se afirma ausencia de fugas
comprobada con LeakSanitizer.

La conexión X11 está bloqueada. `--smoke-test` no llegó a validar la ventana ni a
generar una captura nativa. Ese modo falla si se interrumpe antes de terminar,
y el verificador sólo acepta su mensaje de éxito junto con una captura reciente.
Las imágenes web incluidas se identifican como web.

CMake/CTest no están instalados aquí. El sistema CMake se incluye como opción,
sin atribuirle una ejecución nueva. Windows debe compilarse y comprobarse con
el SDK SFML 2.6 y compilador MinGW compatibles del equipo de presentación.

El verificador fija el directorio de salida para no ejecutar binarios antiguos
cuando exista otra variable SNL_BIN_DIR en el entorno. Esa condición se probó
en la ejecución final. Registra SHA-256 de 153 fuentes/recursos y
21 binarios/bibliotecas. El empaquetador rechaza cambios posteriores.

## Repetir las comprobaciones

```sh
python3 tools/verify.py --sanitizers --native-window --cmake
```

Las comprobaciones bloqueadas no cuentan como aprobadas. Un fallo del programa
impide preparar el paquete. La copia final incluye SDK y bibliotecas Linux;
no instala dependencias globales.

## Demostración

El recorrido manual está en [demo.md](demo.md). Cargar una red, agregar y conectar,
seleccionar una arista, refinar, comprobar métricas, deshacer/rehacer y crear una
rama nueva permite presentar los componentes del segundo workshop.
