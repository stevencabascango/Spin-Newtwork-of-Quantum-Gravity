# Presentación del Workshop 2

Archivo para exponer: **Workshop_2_Spin_Network_Laboratory.pptx**.

Son seis diapositivas en español, en formato 16:9. El texto, los diagramas y los
dos fragmentos de código son editables. Los fragmentos suman siete líneas y
proceden de `include/Application/SimulationController.hpp`.

La presentación cubre el propósito del proyecto, los datos y la interfaz, el
historial, el refinamiento, una demostración breve y la evidencia de pruebas.
Explica por qué se usan las piezas principales y para qué sirven. Las notas del
presentador incluyen las rutas de los fuentes y las aclaraciones para exponer.

El único integrante es Dairon Steven Cabascango Erazo. Los enlaces de GitHub
están en las diapositivas 1 y 6. Los datos se leen de `project.json`.

## Regenerar

Se necesitan `python-pptx` y `Pillow`, indicados en `requirements.txt`.

```sh
python docs/presentation/build_presentation.py
```

En el entorno utilizado para preparar la entrega:

```sh
~/.local/share/uv/tools/markitdown/bin/python docs/presentation/build_presentation.py
markitdown docs/presentation/Workshop_2_Spin_Network_Laboratory.pptx -o docs/presentation/slide_text.md
```

El generador vuelve a leer `docs/verification.json`. Una ejecución posterior de
las pruebas puede actualizar ese registro; regenera la presentación después de
cerrarlo para mantener la fecha y los resultados alineados.

## Comprobación

Se verificaron las seis diapositivas, la geometría de los elementos, los límites
de texto, los enlaces y los fragmentos frente al código. `slide_text.md` conserva
la extracción realizada con MarkItDown. `validation.json` registra la revisión.

`preview/` contiene imágenes y un PDF auxiliar del mismo diseño. Se revisaron
las seis imágenes. Ese visor usa DejaVu como sustituto de Arial y Courier New;
no es una exportación observada de PowerPoint o LibreOffice. El PPTX conserva
sus elementos editables y es el archivo de presentación principal.

Las diapositivas distinguen las ocho suites C++ y las pruebas Node de la prueba
visual SFML, la detección de fugas y Windows. No presentan las restricciones del
entorno como comprobaciones superadas.
