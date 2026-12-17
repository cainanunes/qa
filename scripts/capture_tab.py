"""Serve o site, abre num navegador limpo com duas abas e fotografa a tela inteira, com a barra de abas.

Uso: python capture_tab.py --dist dist --browser safari|chrome|edge --out captura.png [--host localhost --port 4174]
Só usa a biblioteca padrão. Para comparar versões na mesma máquina, dê a cada uma o seu endereço: o ícone fica em cache por endereço.
Também grava captura.requests.txt, com os ícones que o navegador pediu ao servidor.
"""
import argparse, functools, http.server, subprocess, sys, tempfile, threading, time
from pathlib import Path

requests = []


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):
        requests.append(fmt % args)


def run(cmd, check=False):
    print('$', ' '.join(map(str, cmd)), flush=True)
    return subprocess.run(cmd, check=check, timeout=60)


def open_browser(name, urls):
    profile = tempfile.mkdtemp()
    flags = [f'--user-data-dir={profile}', '--no-first-run', '--no-default-browser-check', '--start-maximized', *urls]
    if sys.platform == 'darwin':
        if name == 'safari':
            # Abas sempre visíveis e link externo em aba. Pode falhar por permissão: a captura mostra se pegou.
            for key, kind, value in (('AlwaysShowTabBar', '-bool', 'true'), ('TabCreationPolicy', '-int', '2')):
                run(['defaults', 'write', 'com.apple.Safari', key, kind, value])
            for url in urls:
                run(['open', '-a', 'Safari', url], check=True)
                time.sleep(5)
        else:
            app = {'chrome': 'Google Chrome', 'edge': 'Microsoft Edge'}[name]
            # Direto no executável: na primeira abertura, `open` pode travar por mais de um minuto.
            print('$', app, *flags, flush=True)
            subprocess.Popen([f'/Applications/{app}.app/Contents/MacOS/{app}', *flags],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif sys.platform == 'win32':
        exe = {'chrome': 'chrome', 'edge': 'msedge'}[name]
        run(['cmd', '/c', 'start', '', exe, *flags], check=True)
    else:
        sys.exit('Só macOS e Windows.')


def wait_for_page(path, limit=150):
    """Espera o navegador pedir a página: a primeira abertura numa máquina nova pode demorar."""
    end = time.time() + limit
    while time.time() < end:
        if any(f'GET {path} ' in r for r in requests):
            return
        time.sleep(1)
    print(f'A página {path} não foi pedida em {limit} s.', flush=True)


def close_browser(name):
    if sys.platform == 'darwin':
        run(['killall', {'safari': 'Safari', 'chrome': 'Google Chrome', 'edge': 'Microsoft Edge'}[name]])
    else:
        run(['taskkill', '/F', '/IM', {'chrome': 'chrome.exe', 'edge': 'msedge.exe'}[name]])


def screenshot(out):
    if sys.platform == 'darwin':
        run(['screencapture', '-x', str(out)], check=True)
    else:
        ps = ('Add-Type -AssemblyName System.Windows.Forms,System.Drawing;'
              '$b=[System.Windows.Forms.SystemInformation]::VirtualScreen;'
              '$i=New-Object System.Drawing.Bitmap $b.Width,$b.Height;'
              '$g=[System.Drawing.Graphics]::FromImage($i);$g.CopyFromScreen($b.Location,[System.Drawing.Point]::Empty,$b.Size);'
              f"$i.Save('{out}')")
        run(['powershell', '-NoProfile', '-Command', ps], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dist', required=True); ap.add_argument('--out', required=True)
    ap.add_argument('--browser', required=True, choices=('safari', 'chrome', 'edge'))
    ap.add_argument('--host', default='127.0.0.1'); ap.add_argument('--port', type=int, default=4173)
    a = ap.parse_args()
    out = Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    if not Path(a.dist, 'index.html').is_file():
        sys.exit(f'Build ausente em {a.dist}')
    server = http.server.ThreadingHTTPServer(('127.0.0.1', a.port), functools.partial(Handler, directory=a.dist))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        open_browser(a.browser, [f'http://{a.host}:{a.port}/?tab={n}' for n in (1, 2)])
        wait_for_page('/?tab=2')
        time.sleep(12)
        screenshot(out)
        close_browser(a.browser)
    finally:
        icons = [r for r in requests if 'icon' in r or 'manifest' in r]
        out.with_suffix('.requests.txt').write_text('\n'.join(icons) + '\n', encoding='utf-8')
        print('\n'.join(icons))


if __name__ == '__main__':
    main()
