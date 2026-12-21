"""Rebuild two pairs of native/Web games with a single controlled C edit."""
from pathlib import Path
import tempfile, shutil, subprocess, difflib, os

root = Path(__file__).resolve().parents[1]
out = root / 'build/proof'
out.mkdir(parents=True, exist_ok=True)
sdk = root / '.emsdk/upstream/emscripten'
env = os.environ.copy()
if (sdk / 'emcc').exists():
    env['PATH'] = str(sdk) + os.pathsep + env['PATH']
files = ['Makefile','src/vm.c','src/terminal.c','src/unix.c','generated/data.h',
         'game/levels.json','game/rules.relay','tools/assemble.py','tools/package_web.py',
         'web/game.js','web/index.html','web/style.css']
source = (root/'src/vm.c').read_text()
control = source.replace('    int pc = 0;', '    if (memory[0] == 5) return 0;\n    int pc = 0;', 1)
if source == control:
    raise RuntimeError('Missing vm_run entry')
diff = ''.join(difflib.unified_diff(source.splitlines(True), control.splitlines(True), 'A/vm.c','B/vm.c'))
print(diff)
(out/'change.txt').write_text(diff)
for label, text in [('A',source),('B',control)]:
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in files:
            (work/name).parent.mkdir(exist_ok=True)
            shutil.copyfile(root/name,work/name)
        (work/'src/vm.c').write_text(text)
        print('===',label,'===')
        subprocess.run(['make','native','web'],cwd=work,env=env,check=True)
        folder = out/label
        folder.mkdir(exist_ok=True)
        for name in ('index.html','polar_courier.js','polar_courier.wasm'):
            shutil.copyfile(work/'build/web'/name,folder/name)
        (folder/'vm.c.txt').write_text(text)
        log = subprocess.check_output([str(work/'polar-courier')],input='fq',text=True)
        (folder/'console.txt').write_text(log)
        last = [line for line in log.splitlines() if 'Energy:' in line][-1]
        print('Native F:',last)
        if ('Energy: 28' if label=='A' else 'Energy: 29') not in last:
            raise RuntimeError(last)
for name in ('index.html','polar_courier.js','polar_courier.wasm'):
    same = (out/'A'/name).read_bytes() == (out/'B'/name).read_bytes()
    print(name, 'IDENTICAL' if same else 'DIFFERENT')
    if same == name.endswith('.wasm'):
        raise RuntimeError('Unexpected comparison for ' + name)
shutil.copyfile(root/'web/proof.html',out/'index.html')
