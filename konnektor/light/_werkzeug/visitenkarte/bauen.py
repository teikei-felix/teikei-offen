#!/usr/bin/env python3
"""Baut skills/visitenkarte/visitenkarte.html aus vorlage.html (Schrift, Logo und QR-Baustein eingebettet).
Aufruf: python3 bauen.py · Fassung V1.0 vom 2026-12-31 · erstellt mit der TEIKEI Intelligence
Schrift Geologica: SIL Open Font License 1.1 · qrcode.js: Kazuhiko Arase, MIT"""
import base64,re
from pathlib import Path
H=Path(__file__).resolve().parent; Z=H.parent.parent/'skills'/'visitenkarte'/'visitenkarte.html'
q=(H/'qrcode.js').read_text(encoding='utf8'); kopf=q[:q.index('var qrcode')]
q=kopf+re.sub(r'^\s*(//.*)?\n','',re.sub(r'/\*\*.*?\*/','',q[len(kopf):],flags=re.S),flags=re.M)
t=(H/'vorlage.html').read_text(encoding='utf8')
for a,b in(('@@SCHRIFT@@',base64.b64encode((H/'geologica.woff2').read_bytes()).decode()),('@@LOGO@@',(H/'logo-mosaik.svg').read_text(encoding='utf8').strip()),('@@QR@@',q)): t=t.replace(a,b)
Z.write_text(t,encoding='utf8'); print(Z,len(t))
