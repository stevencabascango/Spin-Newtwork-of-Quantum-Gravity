#!/usr/bin/env python3
"""Build the eight-page final report, with actual evidence and explicit limits."""
from pathlib import Path
import base64
import html
import json

ROOT=Path(__file__).resolve().parents[2]


def read_object(path, optional=False):
    """Missing execution evidence means not run; malformed evidence is an error."""
    if optional and not path.exists():
        return {}
    value=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value,dict):
        raise ValueError(f'Expected a JSON object: {path}')
    return value


project=read_object(ROOT/'project.json')
if not isinstance(project.get('title'),str) or not project['title'].strip():
    raise ValueError('project.json requires a non-empty title')
members=project.get('members')
if not isinstance(members,list) or not members or any(not isinstance(v,str) or not v.strip() for v in members):
    raise ValueError('project.json requires a non-empty list of member names')
repository=project.get('repository')
if not isinstance(repository,str) or not repository.startswith(('https://','http://')):
    raise ValueError('project.json requires an HTTP(S) repository URL')

verification=read_object(ROOT/'docs/verification.json',optional=True)
checks=verification.get('checks',{})
if not isinstance(checks,dict):
    raise ValueError('verification.json checks must be an object')
STATUS={'passed':'Correcto','failed':'Falló','blocked':'Bloqueado','not_run':'No ejecutado'}


def check_record(name):
    value=checks.get(name,{})
    return value if isinstance(value,dict) else {}


def check_status(name):
    value=check_record(name).get('status','not_run')
    return value if isinstance(value,str) and value in STATUS else 'not_run'


def compact_detail(name):
    record=check_record(name)
    for key in ('summary','details','reason','note','message'):
        value=record.get(key)
        if value:
            text=value if isinstance(value,str) else json.dumps(value,ensure_ascii=False)
            text=' '.join(text.split())
            return text if len(text)<=170 else text[:167]+'…'
    return ''


def result_text(name):
    record=check_record(name)
    text=STATUS[check_status(name)]
    if name=='cpp_tests':
        total,passed=record.get('total'),record.get('passed')
        if type(total) is int and type(passed) is int and 0<=passed<=total:
            text+=f': {passed}/{total} suites'
    detail=compact_detail(name)
    return html.escape(text+('. '+detail if detail else ''))


def result_row(name,label):
    return f'<tr><td>{html.escape(label)}</td><td>{result_text(name)}</td></tr>'


recorded_at=verification.get('generated_at')
record_label='Registro de ejecución: '+str(recorded_at) if recorded_at else 'Sin registro de ejecución actual.'
authors_html=html.escape(', '.join(members))
repository_html=html.escape(repository,quote=True)
metadata_html=(f'Integrante: {authors_html}. '
               f'Repositorio: <a href="{repository_html}">{repository_html}</a>.<br>'
               f'{html.escape(record_label)} Datos de autoría en project.json; evidencia en docs/verification.json.')
validation_rows=''.join(result_row(name,label) for name,label in (
    ('desktop_build','Aplicación C++ / SFML'),
    ('cpp_tests','Ocho suites C++'),
    ('web_tests','Pruebas de la demo web'),
    ('sanitizers','ASan / UBSan y fugas'),
    ('native_window','Ventana SFML y captura'),
    ('cmake','CMake / CTest'),
    ('windows','Windows / Code::Blocks'),
))
leaks=check_record('sanitizers').get('leak_detection')
if leaks is True or leaks=='passed':
    leak_note='El registro indica que la detección de fugas estuvo habilitada.'
elif leaks is False or leaks in ('blocked','not_run','disabled'):
    leak_note='No consta una comprobación completada de fugas con detección habilitada.'
else:
    leak_note='Consulte el detalle de sanitizadores: pasar ASan/UBSan no acredita por sí solo una comprobación de fugas.'
# The report uses the established A4 design from the progress report.
style='\n@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;background:#e5e7eb;color:#182532;font:10pt/1.35 Arial,sans-serif}.page{position:relative;width:210mm;height:297mm;padding:14mm 19mm 17mm;background:white;margin:8mm auto;break-after:page;overflow:hidden}.page:last-child{break-after:auto}.header{font-size:8pt;letter-spacing:1.3px;color:#526575;border-bottom:1px solid #dbe3e8;padding-bottom:3mm;margin-bottom:5mm}h1{font-size:28pt;line-height:1.08;letter-spacing:-1px;margin:3mm 0 5mm}h2{font-size:13pt;margin:4mm 0 2mm;color:#25523f}p{margin:2.5mm 0}ol{padding-left:6mm;margin:3mm 0}li{margin:1mm 0}.eyebrow{font-size:8pt;letter-spacing:1px;color:#327255}.subtitle{font-size:15pt;color:#526575}.callout{background:#edf5ea;border-left:3px solid #709c55;padding:4mm;margin:5mm 0}.equation{background:#f1f5f7;padding:4mm;font-size:12pt;line-height:1.7;margin:4mm 0}pre{font:8.7pt/1.4 monospace;white-space:pre-wrap;background:#f1f5f7;padding:4mm;margin:4mm 0}code{font-size:9pt}table{width:100%;border-collapse:collapse;margin:4mm 0;font-size:9.5pt}th,td{text-align:left;padding:2mm;border-bottom:1px solid #dbe3e8}th{background:#edf3f5}.small{font-size:8.5pt;color:#526575}.screenshot{display:block;width:100%;max-height:70mm;object-fit:contain;background:#0b1015;margin-top:5mm}.footer{position:absolute;bottom:10mm;left:19mm;right:19mm;border-top:1px solid #dbe3e8;padding-top:2mm;font-size:8pt;color:#526575;display:flex;justify-content:space-between}a{color:#25523f}@media print{body{background:white}.page{margin:0;box-shadow:none}}'
shot=ROOT/'docs/screenshots/workshop2-sfml.png'
native=shot.is_file() and check_status('native_window')=='passed'
if not native:shot=ROOT/'docs/screenshots/workshop2-web.png'
image='data:image/png;base64,'+base64.b64encode(shot.read_bytes()).decode() if shot.exists() else ''
caption='Captura SFML vinculada a la prueba de ventana registrada como correcta.' if native else 'Imagen de la demo web conservada con el proyecto. JavaScript independiente del núcleo C++; no acredita ejecución de SFML.'
pages=[('Producto final', '''
<p class="eyebrow">WORKSHOP 2 · SEMANAS 7–12</p><h1>Spin Network<br>Laboratory</h1><p class="subtitle">Laboratorio topológico dinámico<br>Producto final en C++17 y SFML 2.6</p>
<div class="callout">Sistema computacional inspirado en redes de espín para construir, visualizar, modificar y analizar grafos dinámicos mediante estructuras propias, integración numérica e invariantes combinatorios.</div>
<h2>Problema y resultado</h2><p>El avance proporcionó almacenamiento, edición y dinámica de grafos. La entrega final agrega reversibilidad: cada cambio topológico puede inspeccionarse, deshacerse o rehacerse. Un refinamiento local muestra cómo transformar la representación conservando componentes, ciclos y característica de Euler.</p>
<p>El programa incluye lista simple, tabla hash, grafo, física y ventana SFML, más lista doble, copias profundas, historial limitado, métricas y panel analítico. Las estructuras evaluadas son implementaciones propias; STL se usa como infraestructura.</p>
<h2>Dos entregas independientes</h2><table><tr><th>Workshop 1</th><th>Workshop 2</th></tr><tr><td>Semanas 1–6: avance funcional.</td><td>Semanas 7–12: producto final.</td></tr><tr><td>Hash, lista simple, grafo, SFML y Verlet.</td><td>Lista doble, historial, invariantes, UI y refinamiento.</td></tr><tr><td>Fuentes, pruebas, informe y binario Linux.</td><td>Todo el avance más implementación final y pruebas.</td></tr></table>
<h2>Precisión científica</h2><p>Las fuerzas son artificiales y organizan la visualización. Los espines son etiquetas semienteras; no se aplican amplitudes cuánticas ni acoplamiento SU(2). El grafo no incluye caras o tetraedros; la subdivisión local no se presenta como movimiento Pachner 3D.</p>
<p class="small">__PROJECT_METADATA__</p>'''),
('Arquitectura y propiedad', '''
<h1>Estructuras propias,<br>responsabilidades claras</h1>
<pre>DesktopApplication ── InputController / Renderer / HUD
       │
       └── SimulationController
             ├── QuantumGraph → HashTable → QuantumVertex
             │                               └─ Lista simple de SpinEdge
             ├── ForceEngine / VerletIntegrator
             ├── StateHistory → Lista doble de TopologicalState
             │                          └─ Copia propia de QuantumGraph
             └── GraphMetrics</pre>
<h2>Modelo de memoria</h2><p>Cada cadena pertenece a unique_ptr: hash, lista simple y lista doble poseen sus nodos siguientes. Cola, cursor y enlace previous son observadores. Un vértice posee su lista de aristas; una arista contiene targetId, nunca un puntero al destino.</p>
<p>Rehash puede cambiar las direcciones de los vértices. Por eso la selección y conexión pendiente usan IDs. Los observadores de findVertex sólo se utilizan durante operaciones que no reconstruyen el grafo. Cada snapshot tiene su propia tabla, vértices y adyacencias.</p>
<h2>Capas</h2><table><tr><th>Componente</th><th>Responsabilidad</th></tr><tr><td>DataStructures</td><td>Lista simple, lista doble y hash FNV-1a.</td></tr><tr><td>Core / Physics</td><td>Grafo, estado físico, fuerzas y paso fijo.</td></tr><tr><td>History / Analysis</td><td>Estados reversibles y métricas.</td></tr><tr><td>Application / Graphics</td><td>Controlador, ventana, eventos, dibujo y panel.</td></tr></table>
<h2>Operaciones seguras</h2><p>Eliminar un vértice elimina sus aristas incidentes. Una arista lógica tiene dos adyacencias recíprocas, pero se cuenta una vez. Se rechazan lazos, duplicados y extremos inexistentes. Rehash y refinamiento se construyen en temporales antes de sustituir el resultado.</p>
<p>Las pruebas del núcleo conservan 5.000 vértices en hash, 1.000 claves forzadas a un bucket y un grafo de 1.000 nodos / 5.000 aristas. La versión final mantiene los contratos del avance y añade reversibilidad.</p>'''),
('Lista doble y copia profunda', '''
<h1>Dos direcciones,<br>un propietario</h1>
<pre>head (unique_ptr)
  [estado 0] ──next──→ [estado 1] ──next──→ [estado 2]
             ←previous         ←previous
                          ↑ cursor       ↑ tail</pre>
<p>Los enlaces next poseen memoria; previous apunta al nodo anterior sin poseerlo. La lista mantiene cabeza, cola, cursor y tamaño. next()/previous() avanzan el cursor en O(1), sin copiar el estado.</p>
<h2>API de DoublyLinkedList</h2><table><tr><th>Operación</th><th>Comportamiento</th></tr><tr><td>pushBack / front / back</td><td>Agregar al final y consultar extremos.</td></tr><tr><td>next / previous / current</td><td>Navegación bidireccional y estado actual.</td></tr><tr><td>popFront / popBack</td><td>Retirar extremos reparando cursor y enlaces.</td></tr><tr><td>eraseAfterCurrent</td><td>Destruir la rama posterior al cursor.</td></tr><tr><td>appendAfterCurrent</td><td>Reservar nuevo nodo, descartar futuro y agregar.</td></tr><tr><td>clear / size</td><td>Limpieza iterativa y contador.</td></tr></table>
<h2>Regla de cinco</h2><p>La tabla hash define destructor, constructor/asignación de copia y constructor/asignación de movimiento. Para el hash predeterminado, los movimientos son noexcept. Una tabla movida se comporta como vacía y puede reutilizarse; la primera inserción reconstruye los buckets.</p>
<p>La copia de un grafo copia tabla, vértices y listas de adyacencia. Las pruebas comparan direcciones: un vértice o arista copiados no comparten memoria interna con el original. Cambiar posición o borrar un nodo en una copia deja intacto el original.</p>
<h2>Destrucción y validación</h2><p>Las cadenas se desmontan iterativamente para evitar recursión proporcional a su longitud. La lista doble se prueba con 100.000 nodos, recorridos en ambos sentidos, eliminación de extremos, cursor, ramificación y copias/movimientos independientes.</p>
<div class="callout">El historial utiliza la lista doble propia. No es un arreglo de snapshots ni una cadena con dos propietarios de la misma memoria.</div>'''),
('Historial, undo y redo', '''
<h1>Volver, avanzar<br>y abrir otra rama</h1>
<pre>TopologicalState:
  step · graph · PhysicsParameters · nextId · operation

G0 ←→ G1 ←→ G2 ←→ G3
            ↑ actual
Nueva edición: G0 ←→ G1 ←→ G2 ←→ G2'</pre>
<h2>Snapshot completo</h2><p>Cada estado almacena una copia profunda del grafo, incluyendo posiciones, velocidades, fijaciones y aristas. También conserva parámetros y el siguiente ID, para que restaurar no provoque colisiones de identificadores.</p>
<p>Undo mueve el cursor al estado anterior y restaura sus datos; redo hace lo mismo al siguiente. Selección, conexión pendiente y arrastre se limpian al restaurar. Se reinicia el acumulador temporal para evitar recuperar tiempo ajeno al estado.</p>
<h2>Política de guardado</h2><table><tr><th>Crea snapshot</th><th>No crea snapshot</th></tr><tr><td>Cargar una red.</td><td>Avanzar física o renderizar.</td></tr><tr><td>Agregar/eliminar vértice.</td><td>Arrastrar o fijar un nodo.</td></tr><tr><td>Agregar/eliminar arista.</td><td>Ajustar parámetros o cámara.</td></tr><tr><td>Refinar una arista.</td><td>Reiniciar sólo posiciones.</td></tr></table>
<p>Undo restaura el instante de la edición topológica guardada, no necesariamente el último frame antes de pulsarlo. Las fijaciones y parámetros se capturan tal como estaban cuando se creó ese snapshot.</p>
<h2>Límite y costos</h2><p>MAX_HISTORY=100 incluye el estado inicial. Si se agrega el estado 101, se elimina el más antiguo. Una edición posterior a undo elimina el futuro. El nodo nuevo se reserva antes de descartar la rama, para conservarla si falla esa reserva.</p>
<p>Memoria esperada O(S(V+E)), con S≤100. Crear y restaurar estados cuesta O(V+E); navegar el cursor es O(1), aunque restaurar implica copiar el grafo.</p>
<h2>Qué comprueba la suite</h2><p>test_history.cpp crea 20 ediciones y comprueba 20 undo/20 redo, copias independientes, parámetros/fijaciones/posiciones, ausencia de snapshots por física, eliminación de rama futura y límite de 100 estados. El resultado de la ejecución figura en la última página.</p>'''),
('Refinamiento e invariantes', '''
<h1>Transformar<br>sin alterar los ciclos</h1>
<div class="equation">u — v → u — w — v<br>ΔV=1 &nbsp; ΔE=1 &nbsp; Δχ=ΔV−ΔE=0</div>
<p>Se inserta w en el punto medio de la arista seleccionada. Las dos nuevas aristas mantienen espín y rigidez; cada una recibe la mitad de la longitud natural. La operación se completa en una copia privada antes de sustituir el grafo y guardar un snapshot.</p>
<h2>Panel analítico</h2><div class="equation">β₀=C &nbsp; β₁=E−V+C<br>χ=V−E=β₀−β₁ &nbsp; grado medio=2E/V</div>
<p>DFS cuenta componentes incluyendo vértices aislados. Para el vacío todos los indicadores son cero. Las métricas se recalculan al cambiar topología o restaurar, evitando DFS en cada frame.</p>
<h2>Casos matemáticos probados</h2><table><tr><th>Grafo</th><th>C</th><th>β₁</th><th>χ</th></tr><tr><td>Árbol conexo, E=V−1</td><td>1</td><td>0</td><td>1</td></tr><tr><td>Ciclo simple, E=V</td><td>1</td><td>1</td><td>0</td></tr><tr><td>Dos ciclos desconectados</td><td>2</td><td>2</td><td>0</td></tr><tr><td>K4, V=4 y E=6</td><td>1</td><td>3</td><td>−2</td></tr></table>
<h2>Verificación independiente</h2><p>Además de la identidad de Euler, validateGraph verifica suma de grados=2E, reciprocidad de adyacencias, destinos existentes, ausencia de lazos/duplicados y unicidad de IDs lógicos. Eso comprueba la representación, no sólo una igualdad calculada desde los mismos contadores.</p>
<p>Un grafo deliberadamente corrompido en las pruebas se rechaza. El refinamiento conserva β₀, β₁ y χ en grafos con ciclos desconectados y en el flujo de interacción final.</p>
<div class="callout">Subdividir una arista es una transformación de un grafo 1D. No requiere tetraedros y no se denomina movimiento Pachner 1→4.</div>'''),
('Física, rendimiento y complejidades', '''
<h1>La física organiza<br>el dibujo</h1>
<p>El producto final conserva el motor del avance: fuerzas elásticas por arista, repulsión por pares regularizada y amortiguamiento. Nodos fijos o arrastrados mantienen velocidad cero durante la integración.</p>
<div class="equation">F_s=k_global·k_arista·(r−L)·dirección<br>F_rep=−k_rep·dirección/(r²+ε²)<br>F_damp=−γv &nbsp;&nbsp; Δt=1/120 s</div>
<h2>Velocity Verlet amortiguado</h2><p>Se aplica medio amortiguamiento exponencial, medio impulso, avance de posición, nueva evaluación de fuerzas, segundo medio impulso y medio amortiguamiento. El factor es exp(−γΔt/(2m)). La separación simétrica trata correctamente la dependencia del amortiguamiento en velocidad.</p>
<p>El acumulador ejecuta pasos completos de 1/120 s independientemente del renderizado. Pausar descarta el tiempo de pausa. Tras un bloqueo largo se recuperan como máximo 12 pasos, evitando una espiral de actualización.</p>
<h2>Pruebas y límites</h2><p>test_physics.cpp compara el estado después de un segundo a 30, 60 y 144 FPS y comprueba que cien nodos y 261 aristas permanecen finitos durante 7.200 pasos, 60 segundos simulados. También comprueba conservación aproximada de energía sin amortiguamiento, disipación, masa, fijación y separación de nodos coincidentes. La última página registra el resultado de la ejecución.</p>
<table><tr><th>Operación</th><th>Costo esperado</th></tr><tr><td>Hash lookup</td><td>O(1); O(V) con colisiones patológicas.</td></tr><tr><td>Snapshot / restore / refinamiento</td><td>O(V+E).</td></tr><tr><td>Memoria del historial</td><td>O(S(V+E)), S≤100.</td></tr><tr><td>Métricas DFS</td><td>O(V+E).</td></tr><tr><td>Física directa por paso</td><td>O(V²+E), dos evaluaciones.</td></tr><tr><td>Dibujo</td><td>O(V+E).</td></tr></table>
<p>El HUD muestra tiempo medio por paso y FPS. Las métricas no se recalculan cada frame. La versión obligatoria no necesita concurrencia; multithreading es opcional y no se utiliza.</p>'''),
('Interfaz y demostración', f'''
<h1>Editar, analizar<br>y regresar</h1>
<p>La interfaz final SFML incluye nodos/aristas seleccionables, arrastre con offset, edición, fijación y pausa. El panel muestra V/E, componentes, ciclos, Euler, grado medio, parámetros, estado de historial y rendimiento.</p>
<table><tr><th>Acción</th><th>Control</th></tr><tr><td>Seleccionar / agregar / conectar / eliminar</td><td>S / A / C / D; Delete para seleccionado.</td></tr><tr><td>Fijar / pausa / posiciones</td><td>P / Space / R.</td></tr><tr><td>Undo / redo / refinamiento</td><td>Left / Right / F.</td></tr><tr><td>Panel / encuadre / redes 20–100</td><td>H / Z / 1–2.</td></tr><tr><td>Repulsión / rigidez / amortiguamiento / longitud</td><td>Up–Down / [–] / ,–. / -–=.</td></tr></table>
<p>Un clic en el punto medio selecciona una arista para Delete o F. Si se selecciona un nodo conectado, F refina su primera arista incidente. El encuadre cambia la cámara, no la geometría. Las longitudes actuales se escalan proporcionalmente al modificar longitud natural.</p>
{'<img class="screenshot" src="'+image+'" alt="Demostración final"/>' if image else ''}<p class="small">{html.escape(caption)}</p>
<h2>Demostración al tutor</h2><p>Cargar red → autoorganización → agregar/conectar → fijar → refinar → mostrar invariantes → undo → redo → nueva rama → pruebas. El guion completo está en docs/demo.md.</p>
<p>Las pruebas web comprueban refinamiento y conservación de ciclos, undo/redo y cámara sin modificar posiciones. Su resultado registrado es {result_text('web_tests')}. La prueba de ventana nativa tiene un resultado independiente: {result_text('native_window')}.</p>'''),
('Validación y archivos entregados', f'''
<h1>Evidencia real<br>y entrega reproducible</h1>
<p class="small">{html.escape(record_label)} El generador lee docs/verification.json; un resultado ausente aparece como no ejecutado.</p>
<table><tr><th>Comprobación</th><th>Estado registrado</th></tr>{validation_rows}</table>
<p>Las suites C++ son core, physics, interaction, doubly_list, history, metrics, final y ui. El test ui comprueba despacho de botones sin crear ventana. Los logs completos acompañan al registro de comprobaciones.</p>
<h2>Alcance de la validación</h2><p>{html.escape(leak_note)} La prueba nativa --smoke-test abre SFML, renderiza cien nodos, guarda captura y comprueba eventos de pausa, parámetros, refinamiento, undo/redo, panel y cierre. La compilación y una imagen web no sustituyen esa prueba. Windows requiere un compilador C++17 y SDK SFML 2.6 compatibles.</p>
<h2>Archivos e instrucciones</h2><p>La entrega independiente Workshop 2 incluye fuentes, recursos, tests, proyecto Code::Blocks/CMake, informe y binarios Linux. Los binarios Linux no son ejecutables Windows. El avance Workshop 1 se conserva por separado.</p>
<pre>./tools/build.sh
node tests/test_web.cjs
./bin/spin_network
./bin/spin_network --smoke-test</pre>
<p>Las funciones del alcance documentado están implementadas. Pachner 3D, CUDA, concurrencia y gravedad cuántica completa no son requisitos de esta entrega.</p>
<p class="small">Referencias: <a href="https://www.sfml-dev.org/documentation/2.6.2/">API oficial SFML 2.6.2</a>; <a href="https://www.sfml-dev.org/tutorials/2.6/getting-started/linux/">Compilación SFML en Linux</a>; código y evidencia reproducible en include/, tests/ y docs/validation.md.</p>''')]
pages[0]=(pages[0][0],pages[0][1].replace('__PROJECT_METADATA__',metadata_html))
sections=[]
for index,(title,body) in enumerate(pages,1):
 sections.append(f'<section class="page"><div class="header">SPIN NETWORK LABORATORY · WORKSHOP 2</div>{body}<footer class="footer"><span>{html.escape(title)}</span><span>{index} / 8</span></footer></section>')
report='<!doctype html><html lang="es"><head><meta charset="utf-8"><title>'+html.escape(project['title'])+' | Informe final</title><style>'+style+'</style></head><body>'+''.join(sections)+'</body></html>'
if __name__=='__main__':
    for target in (ROOT/'docs/report/workshop2.html',ROOT/'site/dist/workshop2-report.html'):
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(report,encoding='utf-8')
    print(f'Final report generated: {len(pages)} A4 sections; metadata: project.json; evidence: docs/verification.json')
