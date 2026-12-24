"""Offline check of both launchers and the sample game. Python standard library only."""
from pathlib import Path
import subprocess
import sys
import tempfile

skill = Path(__file__).resolve().parents[1]
repo = skill.parents[1]
target = 'skills/english-adventure-game/SKILL.md'
for folder, guide in [('.agents','AGENTS.md'),('.claude','CLAUDE.md')]:
    entry = repo / folder / 'skills/english-island/SKILL.md'
    for file in [entry,repo / guide]:
        if target not in file.read_text(encoding='utf8'):
            sys.exit(f'Missing shared path in {file}')
    if 'name: english-island\n' not in entry.read_text(encoding='utf8'):
        sys.exit(f'Invalid launcher {entry}')
    print('PASS',folder,flush=True)
for path in ['SKILL.md','references/design.md','references/workflow.md','scripts/test_game.py','scripts/handoff.py']:
    if not (skill/path).read_text(encoding='utf8').strip():
        sys.exit(f'Empty {path}')
with tempfile.TemporaryDirectory() as tmp:
    out = Path(tmp)/'sample.html'
    subprocess.run([sys.executable,str(skill/'scripts/build.py'),str(skill/'assets/sample.json'),'--out',str(out)],check=True)
    html = out.read_text(encoding='utf8')
    if '__BANK__' in html or 'data:image/webp;base64,UklGR' not in html:
        sys.exit('Missing bank or background')
print('PASS shared game')
