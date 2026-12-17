"""Diz qual desenho do favicon aparece numa captura de tela: small (aba, 8%) ou thin (64 px, linha fina).

Uso: python detect_favicon.py captura.png --icons pasta/com/favicon-48.png e favicon-64.png [--expect small|thin] [--out recorte.png]
Saída: 0 bate com o esperado, 1 não bate, 2 inconclusivo (nenhum desenho reconhecido, ou empate).
"""
import argparse, json, sys
from pathlib import Path
import cv2
import numpy as np

DESIGNS = {'small': 'favicon-48.png', 'thin': 'favicon-64.png'}
MIN_SCORE, MIN_GAP = 0.70, 0.10
SIZES = range(14, 49)  # ícone de 14 a 24 pontos, em telas 1x e 2x


def template(path, size):
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED).astype(np.float32)
    alpha = img[:, :, 3:] / 255
    img = cv2.resize(img[:, :, :3] * alpha, (size, size), interpolation=cv2.INTER_AREA)
    m = max(1, round(size * 0.08))  # sem a borda: canto e moldura variam por navegador
    return img[m:size - m, m:size - m].astype(np.uint8), m


def best(shot, path):
    top = (-1.0, 0, 0, 0)
    for size in SIZES:
        t, m = template(path, size)
        res = cv2.matchTemplate(shot, t, cv2.TM_CCOEFF_NORMED)
        res[~np.isfinite(res)] = -1
        _, score, _, (x, y) = cv2.minMaxLoc(res)
        if score > top[0]:
            top = (float(score), x - m, y - m, size)
    return top


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('shot'); ap.add_argument('--icons', required=True)
    ap.add_argument('--expect', choices=DESIGNS); ap.add_argument('--out')
    ap.add_argument('--top', type=float, default=1.0, help='fração da altura onde procurar, a partir do topo')
    a = ap.parse_args()
    shot = cv2.imread(a.shot, cv2.IMREAD_COLOR)
    if shot is None:
        print(json.dumps({'result': 'inconclusive', 'why': 'captura ausente ou ilegível'})); return 2
    shot = shot[:max(60, int(shot.shape[0] * a.top))]
    found = {k: best(shot, Path(a.icons) / f) for k, f in DESIGNS.items()}
    win, lose = sorted(found, key=lambda k: -found[k][0])
    ok = found[win][0] >= MIN_SCORE and found[win][0] - found[lose][0] >= MIN_GAP
    result = win if ok else 'inconclusive'
    s, x, y, size = found[win]
    print(json.dumps({'result': result, 'expect': a.expect, 'size_px': size, 'at': [x, y],
                      'scores': {k: round(v[0], 3) for k, v in found.items()}}))
    if a.out:
        p = size
        crop = shot[max(0, y - p):y + size + p, max(0, x - p):x + size + p * 6]
        cv2.imwrite(a.out, cv2.resize(crop, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST))
    if result == 'inconclusive':
        return 2
    return 0 if a.expect in (None, result) else 1


if __name__ == '__main__':
    sys.exit(main())
