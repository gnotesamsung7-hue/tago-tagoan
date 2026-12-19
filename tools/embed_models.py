"""Put the Blender models from assets/models/*.glb into the game's HTML files.
Run from the repo root after changing a model:  python3 tools/embed_models.py
"""
import base64, glob, os, re
models = {os.path.basename(p)[:-4]: base64.b64encode(open(p, 'rb').read()).decode()
          for p in sorted(glob.glob('assets/models/*.glb'))}
block = '/*SG_GLB_START*/window.SG_GLB={' + ','.join(f'"{k}":"{v}"' for k, v in models.items()) + '};/*SG_GLB_END*/'
for page in ('app/src/main/assets/index.html', 'docs/index.html'):
    s = open(page, encoding='utf-8').read()
    s, n = re.subn(r'/\*SG_GLB_START\*/.*?/\*SG_GLB_END\*/', lambda m: block, s, flags=re.S)
    assert n == 1, page
    open(page, 'w', encoding='utf-8').write(s)
    print(page, len(models), 'models')
