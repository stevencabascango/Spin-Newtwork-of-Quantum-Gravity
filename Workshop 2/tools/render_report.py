#!/usr/bin/env python3
"""Render the final eight-section HTML report to PDF with PyMuPDF."""
from __future__ import annotations

import argparse
import base64
import html
import json
from pathlib import Path
import re
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--preview-dir', type=Path)
    args = parser.parse_args()
    try:
        import pymupdf
    except ImportError:
        print('PyMuPDF is required to regenerate the PDF. The completed PDF is included.', file=sys.stderr)
        return 2

    root = Path(__file__).resolve().parents[1]
    source = args.input or root / 'docs/report/workshop2.html'
    output = args.output or root / 'docs/report/workshop2.pdf'
    markup = source.read_text(encoding='utf-8')
    styles = '\n'.join(re.findall(r'<style[^>]*>(.*?)</style>', markup, re.S | re.I))
    sections = re.findall(r'<section\b[^>]*class="page"[^>]*>(.*?)</section>', markup, re.S | re.I)
    if len(sections) != 8:
        raise ValueError(f'Expected eight report sections, found {len(sections)}')

    # Fix the paper margins explicitly. Each section remains on its own page.
    mm = 72 / 25.4
    paper = pymupdf.paper_rect('a4')
    content = pymupdf.Rect(19 * mm, 24 * mm, paper.width - 19 * mm, paper.height - 20 * mm)
    font_dir = root / 'assets/fonts'
    archive = pymupdf.Archive(str(font_dir))
    css = styles + '''
    @font-face { font-family: reportfont; src: url(DejaVuSans.ttf); }
    body { font-family: reportfont, sans-serif; font-size: 10pt; color: #182532; }
    pre { font-family: monospace; font-size: 8.5pt; white-space: pre-wrap; }
    th, td { padding: 1.4mm; }
    '''
    document = pymupdf.open()
    layout = []
    for number, section in enumerate(sections, 1):
        footer = re.search(r'<footer\b[^>]*>.*?<span>(.*?)</span>.*?</footer>', section, re.S | re.I)
        title = html.unescape(re.sub(r'<[^>]+>', '', footer.group(1))) if footer else 'Workshop 2'
        body = re.sub(r'<div\b[^>]*class="header"[^>]*>.*?</div>', '', section, flags=re.S | re.I)
        body = re.sub(r'<footer\b[^>]*>.*?</footer>', '', body, flags=re.S | re.I)

        def fit_image(match):
            tag = match.group(0)
            data = re.search(r'src="data:image/png;base64,([^"]+)"', tag)
            if not data:
                return tag
            pixmap = pymupdf.Pixmap(base64.b64decode(data.group(1)))
            height = min(56 * mm, content.width * pixmap.height / pixmap.width)
            width = height * pixmap.width / pixmap.height
            tag = re.sub(r'\sclass="[^"]*"', '', tag)
            tag = tag.rstrip('/>')
            return tag + f' style="width:{width:.2f}pt;height:{height:.2f}pt;"/>'

        body = re.sub(r'<img\b[^>]*>', fit_image, body, flags=re.S | re.I)
        page = document.new_page(width=paper.width, height=paper.height)
        spare, scale = page.insert_htmlbox(content, body, css=css, archive=archive, scale_low=0.80)
        if spare < 0:
            raise ValueError(f'Report page {number} does not fit at a readable scale')
        page.draw_line((19 * mm, 19 * mm), (paper.width - 19 * mm, 19 * mm), color=(0.75, 0.8, 0.82))
        page.insert_text((19 * mm, 16 * mm), 'SPIN NETWORK LABORATORY  |  WORKSHOP 2', fontsize=8, color=(0.3, 0.36, 0.4))
        page.draw_line((19 * mm, paper.height - 15 * mm), (paper.width - 19 * mm, paper.height - 15 * mm), color=(0.75, 0.8, 0.82))
        page.insert_font(fontname='reportfont', fontfile=str(font_dir / 'DejaVuSans.ttf'))
        page.insert_text((19 * mm, paper.height - 10 * mm), title, fontname='reportfont', fontsize=8)
        page.insert_text((paper.width - 31 * mm, paper.height - 10 * mm), f'{number} / 8', fontsize=8)
        layout.append({'page': number, 'title': title, 'scale': round(scale, 5), 'spare_points': round(spare, 3)})

    metadata = json.loads((root / 'project.json').read_text(encoding='utf-8'))
    document.set_metadata({'title': 'Spin Network Laboratory - Workshop 2', 'author': ', '.join(metadata['members']), 'subject': 'Final project, implementation and verification'})
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix('.tmp.pdf')
    document.save(temporary, garbage=4, deflate=True)
    temporary.replace(output)
    evidence = root / 'docs/verification'
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / 'report-layout.json').write_text(json.dumps({'renderer': 'PyMuPDF', 'pages': layout}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    if args.preview_dir:
        args.preview_dir.mkdir(parents=True, exist_ok=True)
        for index, page in enumerate(document, 1):
            page.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2)).save(args.preview_dir / f'page-{index}.png')
    document.close()
    print(f'PDF generated: {output} (8 pages)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
