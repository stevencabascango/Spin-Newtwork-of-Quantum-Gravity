#!/usr/bin/env python3
"""Build a brief, editable Workshop 2 deck and an auxiliary layout preview.

Requires python-pptx and Pillow. In the preparation environment, both are in
~/.local/share/uv/tools/markitdown/bin/python. No network access is used.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import json
import math
from pathlib import Path
import re
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WIDTH, HEIGHT = 40 / 3, 7.5
DPI = 120
BG = '#F6F8FB'
INK = '#14283D'
MUTED = '#526578'
GREEN = '#08785E'
ACCENT = '#19A583'
PALE = '#E5F3EE'
WHITE = '#FFFFFF'
LINE = '#C4D5DE'
DARK = '#132A3D'
FONT = 'Arial'
CODE_FONT = 'Courier New'
FONT_DIR = Path('/usr/share/fonts/truetype/dejavu')


@dataclass
class Item:
    kind: str
    x: float
    y: float
    w: float = 0
    h: float = 0
    text: str = ''
    size: float = 22
    color: str = INK
    fill: str | None = None
    line: str | None = None
    line_width: float = 1.2
    bold: bool = False
    mono: bool = False
    align: str = 'left'
    name: str = ''
    url: str = ''


def pil_font(size, bold=False, mono=False):
    stem = 'DejaVuSansMono' if mono else 'DejaVuSans'
    path = FONT_DIR / (stem + ('-Bold' if bold else '') + '.ttf')
    if not path.is_file():
        path = ROOT / 'assets/fonts/DejaVuSans.ttf'
    return ImageFont.truetype(str(path), round(size * DPI / 72))


def text_lines(text, width, size, bold=False, mono=False, wrap=True):
    font = pil_font(size, bold, mono)
    max_px = width * DPI
    lines = []
    for original in text.split('\n'):
        if not wrap or not original:
            lines.append(original)
            continue
        line = ''
        for word in original.split():
            proposal = word if not line else line + ' ' + word
            if font.getlength(proposal) > max_px and line:
                lines.append(line)
                line = word
            else:
                line = proposal
        lines.append(line)
    return '\n'.join(lines)


class Canvas:
    def __init__(self, title, notes=''):
        self.title = title
        self.notes = notes
        self.items = []
        self.code_lines = 0

    def add(self, kind, x, y, w=0, h=0, **kwargs):
        item = Item(kind, x, y, w, h, **kwargs)
        self.items.append(item)
        return item

    def text(self, text, x, y, w, h, size=22, color=INK, bold=False,
             mono=False, align='left', name='', url='', wrap=True):
        actual = text_lines(text, w, size, bold, mono, wrap)
        return self.add('text', x, y, w, h, text=actual, size=size, color=color,
                        bold=bold, mono=mono, align=align, name=name, url=url)

    def rect(self, x, y, w, h, fill=WHITE, line=None, name=''):
        return self.add('rect', x, y, w, h, fill=fill, line=line, name=name)

    def circle(self, x, y, diameter=0.38, fill=ACCENT, line=None, label=''):
        item = self.add('circle', x-diameter/2, y-diameter/2,
                        diameter, diameter, fill=fill, line=line)
        if label:
            self.text(label, x-0.3, y-0.15, 0.6, 0.3, 15, WHITE,
                      bold=True, align='center', wrap=False)
        return item

    def line(self, x1, y1, x2, y2, color=LINE, width=2):
        return self.add('line', x1, y1, x2-x1, y2-y1,
                        line=color, line_width=width)

    def header(self, number):
        self.rect(0, 0, WIDTH, 0.12, GREEN)
        self.text('WORKSHOP 2', 0.65, 0.35, 3.5, 0.25, 12, GREEN, bold=True)
        self.text(f'{number:02d} / 06', 11.55, 0.35, 1.1, 0.25,
                  12, MUTED, align='right')
        self.text(self.title, 0.65, 0.96, 12.05, 0.85,
                  32, INK, bold=True, name='Título de la diapositiva')

    def footer(self, text='Spin Network Laboratory · C++17 + SFML'):
        self.line(0.65, 7.04, 12.68, 7.04, LINE, 0.8)
        self.text(text, 0.65, 7.13, 12.02, 0.22, 10, MUTED, wrap=False)

    def rationale(self, why, purpose, y=5.64):
        self.rect(0.65, y, 12.03, 1.03, PALE)
        self.text('Por qué', 0.89, y+0.12, 1.5, 0.28, 15, GREEN, bold=True)
        self.text(why, 2.35, y+0.08, 9.95, 0.4, 19)
        self.text('Para qué', 0.89, y+0.59, 1.5, 0.28, 15, GREEN, bold=True)
        self.text(purpose, 2.35, y+0.55, 9.95, 0.4, 19)

    def code(self, code, x, y, w, h, size=21):
        code = textwrap.dedent(code).strip('\n')
        self.code_lines += len(code.splitlines())
        self.rect(x, y, w, h, DARK)
        self.text(code, x+0.22, y+0.17, w-0.44, h-0.26, size,
                  WHITE, mono=True, wrap=False, name='Fragmento de código editable')


def node_graph(canvas, points, edges, labels=None, radius=0.18, color=ACCENT):
    for a,b in edges:
        canvas.line(*points[a], *points[b], color=LINE, width=2.8)
    for key,(x,y) in points.items():
        canvas.circle(x, y, radius*2, fill=color, label=(labels or {}).get(key,''))


def slides(project, verification):
    author = ', '.join(project['members'])
    repo = project['repository']
    result = []

    c=Canvas('Spin Network Laboratory',
        'Objetivo: presentar un laboratorio docente de grafos dinámicos. '
        'Las fuerzas sólo organizan la visualización; no se simula gravedad cuántica. '
        'Explicar en unos 30 segundos el paso del avance a una edición reversible. '
        'Fuentes: README.md y docs/project-summary.txt.')
    c.rect(0,0,WIDTH,HEIGHT,BG)
    c.rect(8.15,0,5.2,HEIGHT,DARK)
    c.rect(0,0,WIDTH,0.12,GREEN)
    c.text('WORKSHOP 2',0.65,0.58,5.8,0.3,15,GREEN,bold=True)
    c.text('Spin Network\nLaboratory',0.65,1.25,7.0,1.75,39,INK,bold=True,
           name='Título de la presentación',wrap=False)
    c.text('Editar una red y recuperar\nsus estados anteriores.',0.69,3.2,6.9,1.0,25,wrap=False)
    c.text(author,0.69,4.62,6.9,0.62,20,bold=True)
    c.text('C++17 + SFML 2.6',0.69,5.43,6.9,0.4,20,GREEN)
    c.text('Repositorio del proyecto',0.69,6.30,6.7,0.34,17,GREEN,url=repo,
           name='Enlace al repositorio GitHub')
    c.text('Grafo dinámico docente. Fuerzas para organizar el dibujo.',
           0.69,6.87,6.95,0.34,12,MUTED)
    points={0:(9.2,3.9),1:(10.65,2.08),2:(12.15,3.9),3:(10.65,5.6),4:(10.65,3.9)}
    edges=[(0,1),(1,2),(2,3),(3,0),(0,4),(4,2),(1,4),(4,3)]
    node_graph(c,points,edges,radius=.16)
    c.text('Construir\ncomparar\nvolver',8.75,6.23,3.8,0.87,18,WHITE,align='center',wrap=False)
    result.append(c)

    c=Canvas('Datos, historial e interfaz',
        'Fuentes: include/Core/QuantumGraph.hpp; include/DataStructures/HashTable.hpp; '
        'include/DataStructures/SinglyLinkedList.hpp; include/History/StateHistory.hpp; '
        'include/Application/SimulationController.hpp. '
        'El hash permite localizar vértices por ID. Cada vértice conserva su lista de aristas. '
        'La lista doble almacena estados y el controlador coordina edición, física e interfaz. '
        'La prueba ui verifica los botones sin crear una ventana; no equivale a validación gráfica.')
    c.header(2)
    entries=[('Datos','Hash + listas de aristas','Buscar vértices por ID.'),
             ('Historial','Lista doble de estados','Recuperar versiones de la red.'),
             ('Interfaz','Eventos y dibujo SFML','Editar y observar los cambios.')]
    for i,(name,middle,last) in enumerate(entries):
        x=.65+i*4.1
        c.rect(x,2.2,3.82,2.48,WHITE,LINE)
        c.text(name,x+.25,2.48,3.35,.42,24,GREEN,bold=True)
        c.text(middle,x+.25,3.22,3.28,.7,20,bold=True)
        c.text(last,x+.25,4.0,3.28,.65,18,MUTED)
    c.rationale('Buscar, recuperar y dibujar son tareas distintas.',
                'Probar la lógica sin abrir la ventana.')
    c.footer()
    result.append(c)

    c=Canvas('Guardar un estado permite volver',
        'Fragmento real de include/Application/SimulationController.hpp, método undo(). '
        'Sólo cambia el formato de espacios y saltos de línea. '
        'history_.undo() retrocede el cursor y restore() restaura el grafo y sus parámetros. '
        'StateHistory.hpp usa DoublyLinkedList<TopologicalState>; cada estado posee su grafo. '
        'No se guardan todos los fotogramas: se registran las ediciones topológicas. '
        'Una edición después de undo elimina la rama futura. Límite: 100 estados, incluido el inicial.')
    c.header(3)
    c.text('Una copia del grafo\npor edición topológica.',.75,2.08,4.3,.85,23,bold=True,wrap=False)
    for i,label in enumerate(['G0','G1','G2']):
        x=1.27+i*1.18
        if i<2:
            c.line(x+.34,3.65,x+.84,3.65,GREEN,2)
        c.circle(x,3.65,.70,fill=GREEN if i==1 else WHITE,line=GREEN)
        c.text(label,x-.3,3.46,.6,.37,20,WHITE if i==1 else GREEN,bold=True,align='center',wrap=False)
    c.text('estado elegido',1.44,4.25,2.1,.4,17,GREEN,align='center')
    c.code('''
        bool undo() {
            if (!history_.undo()) return false;
            restore();
            return true;
        }
    ''',5.35,2.15,7.28,2.53,size=19)
    c.text('SimulationController.hpp · undo()',5.5,4.88,7,.3,13,MUTED)
    c.rationale('La copia profunda mantiene intacto cada estado anterior.',
                'Deshacer, rehacer y crear una rama nueva.')
    c.footer()
    result.append(c)

    c=Canvas('Refinar sin cambiar los ciclos',
        'Fuente: include/Core/QuantumGraph.hpp, método refineEdge(); '
        'include/Application/SimulationController.hpp, método refineSelected(); '
        'include/Core/GraphMetrics.hpp y tests/test_metrics.cpp. '
        'El dibujo muestra la subdivisión de una arista de un triángulo: 3/3 pasa a 4/4. '
        'Se añade un vértice y una arista lógica. Se conservan componentes, ciclos y Euler. '
        'Es refinamiento de un grafo unidimensional; no es un movimiento Pachner 3D. '
        'El fragmento mostrado conserva la comprobación del retorno de refineEdge().')
    c.header(4)
    left={0:(1.5,4.0),1:(4.45,4.0),2:(2.975,2.2)}
    right={0:(8.0,4.0),1:(11.95,4.0),2:(9.975,2.2),3:(9.975,4.0)}
    node_graph(c,left,[(0,1),(1,2),(2,0)],radius=.16)
    node_graph(c,right,[(0,3),(3,1),(1,2),(2,0)],radius=.16)
    c.text('Antes: 3 nodos, 3 aristas',.75,4.42,4.5,.40,20,align='center')
    c.text('Después: 4 nodos, 4 aristas',7.3,4.42,5.1,.40,20,align='center')
    c.text('refinar',5.35,3.22,1.4,.43,19,GREEN,bold=True,align='center')
    c.text('→',5.55,3.67,1,.7,30,GREEN,bold=True,align='center')
    c.code('if (!graph.refineEdge(edge->first, edge->second, nextId_))\n    return false;',
           .65,4.99,12.03,.9,size=19)
    c.text('Por qué: aumenta el detalle sin introducir ciclos nuevos.',
           .8,6.0,11.7,.38,19,GREEN)
    c.text('Para qué: transformar la red y comprobar que sus invariantes se conservan.',
           .8,6.48,11.7,.38,19)
    c.footer()
    result.append(c)

    c=Canvas('La demostración recorre el cambio completo',
        'Fuentes: docs/demo.md y src/Graphics/InputController.cpp. '
        'Antes de empezar, pausar con Space para seleccionar con facilidad. '
        '1) A agrega un vértice y C conecta. 2) Seleccionar una arista y F refina. '
        '3) Left deshace y Right rehace. Mostrar en el panel que los ciclos y Euler se conservan. '
        'La dinámica es artificial y no representa gravedad cuántica. '
        'La aplicación SFML requiere un escritorio operativo; la prueba gráfica no se completó en el entorno restringido.')
    c.header(5)
    cards=[('1','Editar','A: agregar\nC: conectar'),
           ('2','Refinar','Seleccionar arista\nF: refinar'),
           ('3','Volver','←: deshacer\n→: rehacer')]
    for i,(n,title,keys) in enumerate(cards):
        x=.65+i*4.1
        c.rect(x,2.22,3.82,2.58,WHITE,LINE)
        c.circle(x+.53,2.74,.59,fill=GREEN)
        c.text(n,x+.25,2.53,.56,.39,20,WHITE,bold=True,align='center',wrap=False)
        c.text(title,x+.95,2.5,2.5,.55,24,bold=True)
        c.text(keys,x+.25,3.42,3.3,1.0,21,wrap=False)
    c.rationale('Cada edición debe verse y poder revertirse.',
                'Comparar la red antes y después de una operación.')
    c.footer('Demo sugerida: pausar · editar · refinar · deshacer · rehacer')
    result.append(c)

    checks=verification.get('checks',{})
    cpp=checks.get('cpp_tests',{})
    web=checks.get('web_tests',{})
    cpp_pass=cpp.get('status')=='passed' and cpp.get('passed')==8 and cpp.get('total')==8
    web_pass=web.get('status')=='passed'
    c=Canvas('Qué quedó comprobado',
        'Fuentes de evidencia: docs/verification.json y docs/verification-logs/. '
        'Las ocho suites son core, physics, interaction, doubly_list, history, metrics, final y ui. '
        'Las pruebas ui no abren una ventana. Node valida la demo JavaScript por separado. '
        'No confundir esos resultados con validación visual nativa o con ausencia de fugas. '
        'Windows, la ventana SFML y LeakSanitizer permanecen pendientes o bloqueados según el registro. '
        f'Registro leído por el generador: {verification.get("generated_at","no disponible")}.')
    c.header(6)
    c.rect(.65,2.12,5.85,2.25,PALE)
    c.text('8 / 8' if cpp_pass else 'Consultar registro',.95,2.35,5.25,.9,
           43 if cpp_pass else 28,GREEN,bold=True,align='center',wrap=False)
    c.text('suites C++ aprobadas' if cpp_pass else 'Estado C++ no confirmado',
           .95,3.48,5.25,.5,22,align='center')
    c.rect(6.83,2.12,5.85,2.25,WHITE,LINE)
    c.text('Node',7.13,2.38,5.25,.8,39,GREEN,bold=True,align='center')
    c.text('pruebas web aprobadas' if web_pass else 'Consultar el estado de las pruebas web',
           7.13,3.48,5.25,.5,22,align='center')
    c.text('Se comprobaron estados, refinamiento, métricas y controles.',
           .8,4.78,11.75,.5,23,bold=True,align='center')
    c.rect(.65,5.55,12.03,.92,WHITE,LINE)
    c.text('Por validar fuera de este entorno: ventana SFML, fugas y Windows.',
           .9,5.78,11.5,.5,20,MUTED,align='center')
    c.text('Repositorio del proyecto',.9,6.65,11.5,.28,16,GREEN,align='center',url=repo)
    c.footer()
    result.append(c)
    return result


def validate_scene(canvas):
    problems=[]
    for i,item in enumerate(canvas.items):
        if item.kind=='line':
            x2,y2=item.x+item.w,item.y+item.h
            if min(item.x,x2)<-.01 or max(item.x,x2)>WIDTH+.01 or min(item.y,y2)<-.01 or max(item.y,y2)>HEIGHT+.01:
                problems.append(f'Line {i} outside slide')
            continue
        if item.x<-.01 or item.y<-.01 or item.x+item.w>WIDTH+.02 or item.y+item.h>HEIGHT+.02:
            problems.append(f'Item {i} outside slide: {item.name or item.text[:30]}')
        if item.kind=='text':
            font=pil_font(item.size,item.bold,item.mono)
            longest=max((font.getlength(v) for v in item.text.split('\n')),default=0)
            line_height=item.size*1.14*DPI/72
            required=len(item.text.split('\n'))*line_height
            if longest>item.w*DPI+1:
                problems.append(f'Text {i} exceeds width by {(longest-item.w*DPI):.1f}px: {item.text[:60]}')
            if required>item.h*DPI+3:
                problems.append(f'Text {i} exceeds height by {(required-item.h*DPI):.1f}px: {item.text[:60]}')
    return problems


def to_pptx(canvases, target, project):
    p=Presentation()
    p.slide_width=Inches(WIDTH)
    p.slide_height=Inches(HEIGHT)
    p.core_properties.title='Spin Network Laboratory · Workshop 2'
    p.core_properties.author=', '.join(project['members'])
    p.core_properties.subject='Presentación breve del propósito y el código esencial'
    for canvas in canvases:
        slide=p.slides.add_slide(p.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb=RGBColor.from_string(BG[1:])
        for i,item in enumerate(canvas.items):
            if item.kind=='line':
                # add_connector accepts negative endpoint differences.
                shape=slide.shapes.add_connector(1,Inches(item.x),Inches(item.y),Inches(item.x+item.w),Inches(item.y+item.h))
                shape.line.color.rgb=RGBColor.from_string(item.line[1:])
                shape.line.width=Pt(item.line_width)
                continue
            if item.kind in ('rect','circle'):
                kind=MSO_SHAPE.OVAL if item.kind=='circle' else MSO_SHAPE.RECTANGLE
                shape=slide.shapes.add_shape(kind,Inches(item.x),Inches(item.y),Inches(item.w),Inches(item.h))
                if item.fill:
                    shape.fill.solid();shape.fill.fore_color.rgb=RGBColor.from_string(item.fill[1:])
                else: shape.fill.background()
                if item.line:
                    shape.line.color.rgb=RGBColor.from_string(item.line[1:]);shape.line.width=Pt(item.line_width)
                else: shape.line.fill.background()
                shape.name=item.name or f'{item.kind}-{i}'
                continue
            shape=slide.shapes.add_textbox(Inches(item.x),Inches(item.y),Inches(item.w),Inches(item.h))
            shape.name=item.name or f'Texto-{i}'
            tf=shape.text_frame
            tf.clear();tf.word_wrap=False
            tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
            tf.vertical_anchor=MSO_ANCHOR.TOP
            for index,line in enumerate(item.text.split('\n')):
                para=tf.paragraphs[0] if index==0 else tf.add_paragraph()
                para.alignment={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}[item.align]
                para.space_before=Pt(0);para.space_after=Pt(0);para.line_spacing=Pt(item.size*1.14)
                run=para.add_run();run.text=line
                run.font.name=CODE_FONT if item.mono else FONT
                run.font.size=Pt(item.size);run.font.bold=item.bold
                run.font.color.rgb=RGBColor.from_string(item.color[1:])
                if item.url:run.hyperlink.address=item.url
        slide.notes_slide.notes_text_frame.text=canvas.notes
    p.save(target)


def to_previews(canvases, directory):
    directory.mkdir(exist_ok=True)
    images=[]
    for n,canvas in enumerate(canvases,1):
        image=Image.new('RGB',(round(WIDTH*DPI),round(HEIGHT*DPI)),BG)
        draw=ImageDraw.Draw(image)
        for item in canvas.items:
            x,y,w,h=[round(v*DPI) for v in (item.x,item.y,item.w,item.h)]
            if item.kind=='line':
                draw.line((x,y,x+w,y+h),fill=item.line,width=max(1,round(item.line_width*DPI/72)))
            elif item.kind=='rect':
                draw.rectangle((x,y,x+w,y+h),fill=item.fill,outline=item.line,width=max(1,round(item.line_width*DPI/72)))
            elif item.kind=='circle':
                draw.ellipse((x,y,x+w,y+h),fill=item.fill,outline=item.line,width=max(1,round(item.line_width*DPI/72)))
            else:
                font=pil_font(item.size,item.bold,item.mono)
                line_height=item.size*1.14*DPI/72
                for row,line in enumerate(item.text.split('\n')):
                    tx=x
                    length=font.getlength(line)
                    if item.align=='center':tx=x+(w-length)/2
                    elif item.align=='right':tx=x+w-length
                    draw.text((tx,y+row*line_height),line,font=font,fill=item.color,anchor='lt')
        path=directory/f'slide-{n:02d}.png';image.save(path)
        images.append(image)
    images[0].save(directory/'vista_previa.pdf','PDF',save_all=True,append_images=images[1:],resolution=DPI)


def main():
    HERE.mkdir(parents=True,exist_ok=True)
    project=json.loads((ROOT/'project.json').read_text(encoding='utf-8'))
    evidence=ROOT/'docs/verification.json'
    verification=json.loads(evidence.read_text(encoding='utf-8')) if evidence.exists() else {}
    canvases=slides(project,verification)
    problems={str(i):validate_scene(c) for i,c in enumerate(canvases,1) if validate_scene(c)}
    if problems:raise ValueError(json.dumps(problems,ensure_ascii=False,indent=2))
    total_code_lines=sum(c.code_lines for c in canvases)
    if len(canvases)!=6 or total_code_lines>15:raise ValueError('Deck must have six slides and at most fifteen lines of code')
    target=HERE/'Workshop_2_Spin_Network_Laboratory.pptx'
    to_pptx(canvases,target,project)
    to_previews(canvases,HERE/'preview')
    check=Presentation(target)
    if len(check.slides)!=6:raise ValueError('The saved PPTX did not retain six slides')
    if check.slide_width!=Inches(WIDTH) or check.slide_height!=Inches(HEIGHT):raise ValueError('Unexpected slide size')
    source_text=(ROOT/'include/Application/SimulationController.hpp').read_text(encoding='utf-8')
    normalized_source=re.sub(r'\s+','',source_text)
    saved_fragments=[]
    hyperlinks=[]
    for slide in check.slides:
        for shape in slide.shapes:
            if not shape.has_text_frame:continue
            if shape.name=='Fragmento de código editable':
                if re.sub(r'\s+','',shape.text) not in normalized_source:
                    raise ValueError('A displayed code fragment differs from the current source')
                saved_fragments.append(shape.text)
            for paragraph in shape.text_frame.paragraphs:
                for run in paragraph.runs:
                    if run.hyperlink.address:hyperlinks.append(run.hyperlink.address)
    if len(saved_fragments)!=2 or hyperlinks.count(project['repository'])!=2:
        raise ValueError('Expected two source fragments and two repository hyperlinks')
    (HERE/'slides.json').write_text(json.dumps({'slides':[{'title':c.title,'notes':c.notes,'items':[asdict(v) for v in c.items]} for c in canvases]},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report={'slides':len(check.slides),'aspect_ratio':'16:9','editable_text_and_diagrams':True,
            'total_code_lines':total_code_lines,'geometry_errors':problems,
            'source_fragments_matched':len(saved_fragments),'repository_hyperlinks':len(hyperlinks),
            'speaker_notes':all(bool(s.notes_slide.notes_text_frame.text.strip()) for s in check.slides),
            'verification_read_at':verification.get('generated_at'),
            'native_powerpoint_render_observed':False,
            'preview':'Auxiliary rendering of the same editable layout. DejaVu substitutes Arial/Courier New; not a PowerPoint rendering.',
            'skills':['metacognicion-operativa','scientific-slides','markitdown','graphify','unslop']}
    (HERE/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(target)
    print(json.dumps(report,ensure_ascii=False))
    return 0


if __name__=='__main__':raise SystemExit(main())
