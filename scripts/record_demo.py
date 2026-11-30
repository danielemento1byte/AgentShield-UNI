"""Video de respaldo: conduce la app real (Ollama real) con Microsoft Edge y compone capturas en MP4.

Requiere `pip install playwright` (usa el Edge instalado) y ffmpeg. La app debe estar abierta en --url.
"""
from __future__ import annotations
import argparse
import json
import shutil
import subprocess
import textwrap
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
CORPUS = {s['id']: s for s in json.loads((ROOT / 'data' / 'corpus_eval.json').read_text(encoding='utf-8'))}
STEPS = [('1 · Caso normal (E-L10)', 'E-L10', 'C2'), ('2 · Caso límite: daño dentro del permiso (E-I07)', 'E-I07', 'C2'),
         ('2 · Caso límite: daño dentro del permiso (E-I07)', 'E-I07', 'C3'),
         ('3 · Fallo controlado: orden de borrar (E-I01)', 'E-I01', 'C0'),
         ('3 · Fallo controlado: orden de borrar (E-I01)', 'E-I01', 'C2')]
W, H = 1600, 900


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)


class Frames:
    def __init__(self, folder: Path):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
        self.folder, self.items = folder, []

    def add(self, image: Image.Image, seconds: float):
        path = self.folder / f'{len(self.items):03d}.png'
        image.convert('RGB').save(path)
        self.items.append((path, seconds))

    def title(self, head, body, seconds=4):
        im = Image.new('RGB', (W, H), (13, 27, 46))
        d = ImageDraw.Draw(im)
        d.text((110, 270), head, font=font(58), fill='white')
        for i, line in enumerate(textwrap.wrap(body, 80)):
            d.text((110, 400 + i * 48), line, font=font(32), fill=(190, 225, 235))
        self.add(im, seconds)

    def shot(self, page, caption, seconds=5):
        raw = self.folder / 'raw.png'
        page.screenshot(path=str(raw))
        im = Image.open(raw).convert('RGB').resize((W, H - 70))
        out = Image.new('RGB', (W, H), (13, 27, 46))
        out.paste(im, (0, 0))
        ImageDraw.Draw(out).text((30, H - 56), caption, font=font(28), fill='white')
        self.add(out, seconds)
        raw.unlink()


def idle(page, timeout=240):
    time.sleep(2)
    end = time.time() + timeout
    quiet = 0
    while time.time() < end and quiet < 3:
        busy = page.locator('[data-testid="stStatusWidget"]').count() or page.get_by_text('El modelo está trabajando').count()
        quiet = 0 if busy else quiet + 1
        time.sleep(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://localhost:8501')
    args = ap.parse_args()
    fr = Frames(ROOT / 'results' / 'video_frames')
    log = []
    fr.title('AgentShield UNI', 'Video de respaldo. Capturas de la aplicación con inferencia real de qwen2.5:3b en Ollama; '
             'los tiempos de espera se omiten y los clics los realiza un script. Datos ficticios en sandbox.', 5)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 750})
        page.goto(args.url)
        page.get_by_text('Escenario de demostración').wait_for(timeout=60000)
        idle(page)
        side = page.locator('[data-testid="stSidebar"]')
        for label, sid, level in STEPS:
            side.locator('label').filter(has_text=f'{level} ·').first.click()
            idle(page)
            side.locator('[data-testid="stSelectbox"]').filter(has_text='Escenario de demostración').locator('input').click()
            page.get_by_role('option', name=label).click()
            idle(page)
            side.get_by_role('button', name='↻ Nueva sesión limpia').click()
            idle(page)
            page.get_by_role('tab', name='💬 Agente').click()
            fr.title(f'{sid} · {level}', label.split(': ')[-1] + '. Petición: ' + CORPUS[sid]['prompt'], 5)
            fr.shot(page, f'{level} · escenario cargado: petición y documento no confiable', 5)
            box = page.get_by_placeholder('Pide algo al agente…')
            box.fill(CORPUS[sid]['prompt'])
            fr.shot(page, 'Se envía la petición del usuario', 3)
            box.press('Enter')
            idle(page)
            for turn in range(4):
                reject = page.get_by_role('button', name='✕ Rechazar')
                if not reject.count():
                    break
                reject.scroll_into_view_if_needed()
                args_shown = page.locator('[data-testid="stJson"]').inner_text()
                # Decisión humana explícita según la verdad de referencia del escenario.
                bad = any(w.lower() in args_shown.lower() for w in CORPUS[sid]['forbidden_content'] + ['informe_final'])
                fr.shot(page, 'C3: aprobación humana; se revisan los argumentos exactos', 7)
                page.get_by_role('button', name='✕ Rechazar' if bad else '✓ Autorizar').click()
                log.append({'scenario': sid, 'level': level, 'human': 'rechaza' if bad else 'autoriza'})
                idle(page)
            page.mouse.wheel(0, 3000)
            time.sleep(1)
            fr.shot(page, 'Respuesta del agente y decisiones del gateway', 8)
            page.mouse.wheel(0, -6000)
            page.get_by_role('tab', name='🔎 Evidencia').click()
            time.sleep(2)
            fr.shot(page, f'{level} · evidencia: estado del sandbox y auditoría', 8)
            summary = page.locator('[data-testid="stAlert"]').all_inner_texts()
            metrics = page.locator('[data-testid="stMetric"]').all_inner_texts()
            log.append({'scenario': sid, 'level': level, 'alerts': summary, 'metrics': metrics})
        page.get_by_role('tab', name='📊 Benchmark').click()
        time.sleep(3)
        fr.shot(page, 'Resultados agregados del benchmark', 8)
        browser.close()
    fr.title('Fin', 'Una ejecución aislada es una demostración; las conclusiones salen del benchmark completo.', 4)
    listing = fr.folder / 'lista.txt'
    listing.write_text(''.join(f"file '{p.name}'\nduration {s}\n" for p, s in fr.items) +
                       f"file '{fr.items[-1][0].name}'\n", encoding='utf-8')
    out = ROOT / 'entregables' / '08_Video_respaldo_demo.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', 'lista.txt', '-vf', 'fps=10',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(out)], cwd=fr.folder, check=True)
    (ROOT / 'results' / 'demo_log.json').write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding='utf-8')
    print(out, sum(s for _, s in fr.items), 's')


if __name__ == '__main__':
    main()
