"""Descompila los script/*.l (Lua 5.1) de MAO a extracted_luas/ (el ultimo pak gana)
y cada version vieja a extracted_luas/_por_pak/<pak>/."""
import subprocess, pathlib, sys
R = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT = R / 'extracted', R / 'extracted_luas'
JAR = R / 'tools' / 'unluac.jar'
PAKS = ['data1', 'update', 'update2', 'UPDATE19', 'UPDATE20', 'UPDATE21', 'update22']
ok = mal = 0
for pak in PAKS:
    for d in ('script', 'mscript'):
        for f in sorted((SRC / pak / d).glob('*.l')):
            r = subprocess.run(['java', '-jar', str(JAR), str(f)], capture_output=True, text=True)
            if r.returncode or not r.stdout.strip():
                mal += 1; print('FALLO', pak, f.name, r.stderr[:200]); continue
            for o in (OUT / '_por_pak' / pak / (f.stem + '.lua'), OUT / (f.stem + '.lua')):
                o.parent.mkdir(parents=True, exist_ok=True); o.write_text(r.stdout, encoding='utf-8')
            ok += 1
print('ok', ok, 'fallos', mal)
