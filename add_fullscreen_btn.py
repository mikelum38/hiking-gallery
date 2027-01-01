"""Injecte le bouton plein ecran mobile avant </body> dans les templates.

Exclut years.html et home.html (deja equipes avec leur propre version).
Icône SVG inline : aucune dependance a FontAwesome.
"""
import glob
import io
import os

EXPAND = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
          'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
          'stroke-linejoin="round"><path d="M8 3H5a2 2 0 0 0-2 2v3m18 0V5a2 2 0 0 0-2-2h-3'
          'm0 18h3a2 2 0 0 0 2-2v-3M3 16v3a2 2 0 0 0 2 2h3"/></svg>')
COMPRESS = ('<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
            'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
            'stroke-linejoin="round"><path d="M8 3v3a2 2 0 0 1-2 2H3m18 0h-3a2 2 0 0 1-2-2V3'
            'm0 18v-3a2 2 0 0 1 2-2h3M3 16h3a2 2 0 0 1 2 2v3"/></svg>')

BLOCK = """
    <style>
    .fullscreen-btn {
        display: none;
    }
    @media (max-width: 768px) {
        .fullscreen-btn {
            display: flex;
            position: fixed;
            top: 12px;
            right: 12px;
            width: 38px;
            height: 38px;
            border-radius: 50%;
            background: rgba(0, 0, 0, 0.4);
            border: 2px solid rgba(255, 255, 255, 0.3);
            color: white;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            z-index: 2000;
            backdrop-filter: blur(5px);
            -webkit-backdrop-filter: blur(5px);
        }
        .fullscreen-btn:active {
            background: rgba(255, 255, 255, 0.3);
        }
    }
    </style>
    <button class="fullscreen-btn" id="fullscreenBtn" aria-label="Plein ecran" title="Plein ecran">""" + EXPAND + """</button>
    <script>
    (function () {
        var btn = document.getElementById('fullscreenBtn');
        if (!btn) return;
        var supported = document.documentElement.requestFullscreen ||
                        document.documentElement.webkitRequestFullscreen;
        if (!supported) { btn.style.display = 'none'; return; }
        var ICON_EXPAND = __EXPAND__;
        var ICON_COMPRESS = __COMPRESS__;
        btn.addEventListener('click', function () {
            if (document.fullscreenElement || document.webkitFullscreenElement) {
                (document.exitFullscreen || document.webkitExitFullscreen).call(document);
            } else {
                var req = document.documentElement.requestFullscreen ||
                          document.documentElement.webkitRequestFullscreen;
                req.call(document.documentElement).catch(function () {});
            }
        });
        function updateIcon() {
            var fs = document.fullscreenElement || document.webkitFullscreenElement;
            btn.innerHTML = fs ? ICON_COMPRESS : ICON_EXPAND;
        }
        document.addEventListener('fullscreenchange', updateIcon);
        document.addEventListener('webkitfullscreenchange', updateIcon);
    })();
    </script>
"""

import json
BLOCK = (BLOCK
         .replace('__EXPAND__', json.dumps(EXPAND))
         .replace('__COMPRESS__', json.dumps(COMPRESS)))

EXCLUDED = {'years.html', 'home.html'}
count = 0
for path in glob.glob('templates/*.html'):
    name = os.path.basename(path)
    if name in EXCLUDED:
        continue
    with io.open(path, encoding='utf-8') as f:
        s = f.read()
    if 'fullscreenBtn' in s:
        continue
    idx = s.rfind('</body>')
    if idx == -1:
        print('PAS DE BODY:', path)
        continue
    s = s[:idx] + BLOCK + s[idx:]
    with io.open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(s)
    count += 1
print(count, 'templates modifies')
