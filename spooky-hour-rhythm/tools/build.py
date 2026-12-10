"""Builds the single-file game (index.html) from tools/game_template.html + assets/.
Run from the repo root:  python tools/build.py
"""
import base64

def b64(p): return base64.b64encode(open(p, 'rb').read()).decode()

t = open('tools/game_template.html', encoding='utf-8').read()
t = (t.replace('__AUDIO__',  b64('assets/rhythm_rush.mp3'))
      .replace('__AUDIO2__', b64('assets/snake.mp3'))
      .replace('__AUDIO3__', b64('assets/rolling_pumpkin.mp3'))
      .replace('__MEL__',    open('assets/snake_mel.json').read())
      .replace('__MEL3__',   open('assets/pumpkin_mel.json').read()))
open('index.html', 'w', encoding='utf-8').write(t)
print('index.html written,', len(t) // 1024, 'KB')
