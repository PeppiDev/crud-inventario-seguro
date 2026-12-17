"""Une las secciones del informe y genera el PDF.

Uso, desde la raíz del repo:
  python docs/eval4/generar_pdf.py datos.json salida.pdf [--borrador]
Necesita playwright y markdown. CHROMIUM indica otro navegador (opcional).
datos.json completa los campos {{CAMPO}}. Sin --borrador, falla si falta un
campo, una sección o una imagen: así no se entrega un informe incompleto.
"""
import json
import os
import re
import sys
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
SECCIONES = ['01-identificacion', '02-arquitectura', '03-api-cliente', '04-postgresql-neon',
             '05-pruebas-ci', '06-cd', '06b-caso-fallido', '07-ia-referencias', '08-conclusiones']
borrador = '--borrador' in sys.argv
datos = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
faltas, partes = [], []
for nombre in SECCIONES:
    archivo = AQUI / f'{nombre}.md'
    if archivo.exists():
        partes.append(archivo.read_text(encoding='utf-8').strip())
    else:
        faltas.append(f'sección {nombre}')
        partes.append(f'## {nombre}\n\n**[PENDIENTE]**')
md = '\n\n'.join(partes)


def campo(m):
    if datos.get(m[1]):
        return str(datos[m[1]])
    faltas.append(f'campo {m[1]}')
    return '[PENDIENTE]'


md = re.sub(r'\{\{(\w+)\}\}', campo, md)
for ruta in re.findall(r'!\[[^\]]*\]\(([^)]+)\)', md):
    if not (AQUI / ruta).exists():
        faltas.append(f'imagen {ruta}')
if faltas:
    print('Falta:', *faltas, sep='\n  - ')
    if not borrador:
        sys.exit(1)

CSS = """
@page { size: A4; }
body { font: 10.5pt/1.5 'Noto Sans','Liberation Sans',Arial,sans-serif; color: #222; margin: 0; }
h2 { color: #E31B23; font-size: 16pt; border-bottom: 2pt solid #999; padding-bottom: 3pt; margin: 20pt 0 8pt; break-after: avoid; }
h3 { color: #B5121B; font-size: 12.5pt; margin: 14pt 0 5pt; break-after: avoid; }
p { margin: 5pt 0; } ul, ol { margin: 5pt 0; padding-left: 18pt; } li { margin: 3pt 0; }
a { color: #B5121B; overflow-wrap: anywhere; }
table { border-collapse: collapse; width: 100%; margin: 7pt 0 10pt; font-size: 9pt; }
th { background: #58595B; color: #fff; text-align: left; padding: 4pt 6pt; }
td { border: .5pt solid #ccc; padding: 4pt 6pt; vertical-align: top; overflow-wrap: break-word; }
tr { break-inside: avoid; } tr:nth-child(even) td { background: #f5f5f5; }
code { font: 8.6pt 'Noto Sans Mono','DejaVu Sans Mono',monospace; background: #eee; padding: 0 2pt; overflow-wrap: anywhere; }
pre { background: #f1f1f1; border-left: 3pt solid #E31B23; padding: 6pt 8pt; white-space: pre-wrap; break-inside: avoid; }
pre code { background: none; padding: 0; }
img { display: block; max-width: 100%; max-height: 98mm; margin: 8pt auto 3pt; border: .5pt solid #bbb; break-after: avoid; }
p:has(> img) { break-after: avoid; break-inside: avoid; }
img.chica { display: inline-block; width: 48.5%; margin: 8pt .5% 3pt; }
.pie { text-align: center; font-size: 8.6pt; font-style: italic; color: #555; margin: 0 4% 10pt; }
.portada { height: 245mm; display: flex; flex-direction: column; justify-content: center; text-align: center; break-after: page; }
.portada .marca { position: absolute; top: 0; left: 0; background: #E31B23; color: #fff; font-weight: bold; font-size: 15pt; padding: 16pt 22pt; }
.portada h1 { color: #E31B23; font-size: 30pt; margin: 0; } .portada .sub { font-size: 14pt; font-weight: bold; margin: 8pt 0 30pt; }
.portada table { width: 78%; margin: 0 auto; text-align: left; font-size: 10.5pt; } .portada th { width: 30%; }
"""
portada = f"""<section class="portada"><div class="marca">INACAP</div><h1>Evaluación N° 4</h1>
<p class="sub">API, despliegue en la nube y CI/CD</p><table>
<tr><th>Asignatura</th><td>Desarrollo Seguro</td></tr><tr><th>Docente</th><td>Fernando Rosas</td></tr>
<tr><th>Integrantes</th><td>Benjamín Ulloa<br>Vicente Castillo</td></tr>
<tr><th>URL pública</th><td>https://crud-inventario-seguro.onrender.com</td></tr>
<tr><th>Repositorio</th><td>https://github.com/PeppiDev/crud-inventario-seguro</td></tr>
<tr><th>Fecha</th><td>17 de diciembre de 2026</td></tr></table></section>"""
cuerpo = markdown.markdown(md, extensions=['tables', 'fenced_code', 'attr_list', 'md_in_html', 'sane_lists'])
html = f'<!doctype html><html lang="es"><meta charset="utf-8"><title>Evaluación 4 · Desarrollo Seguro</title><style>{CSS}</style>{portada}{cuerpo}</html>'
tmp = AQUI / 'informe.render.html'
tmp.write_text(html, encoding='utf-8')
try:
    with sync_playwright() as p:
        navegador = p.chromium.launch(executable_path=os.getenv('CHROMIUM') or None)
        pagina = navegador.new_page()
        pagina.goto(tmp.as_uri())
        pagina.wait_for_load_state('networkidle')
        pagina.pdf(path=sys.argv[2], format='A4', print_background=True, display_header_footer=True,
                   header_template='<span></span>',
                   footer_template='<div style="font:8pt sans-serif;color:#666;width:100%;text-align:center">Desarrollo Seguro · Evaluación N° 4 · Ulloa – Castillo · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
                   margin={'top': '16mm', 'bottom': '18mm', 'left': '17mm', 'right': '17mm'})
        navegador.close()
finally:
    tmp.unlink()
print('ok', sys.argv[2])
