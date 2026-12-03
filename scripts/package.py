import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT=Path(__file__).resolve().parents[1]
files=[]
for p in sorted(ROOT.rglob('*')):
    relative=p.relative_to(ROOT)
    if not p.is_file() or any(part in {'__pycache__','.git','.venv','exports','qa'} for part in relative.parts):
        continue
    if p.suffix in {'.log','.pyc','.zip'} or p.name=='MANIFEST.json':
        continue
    files.append(p)
manifest={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
manifest_file=ROOT/'MANIFEST.json'
manifest_file.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
out=ROOT.parent/(ROOT.name+'.zip')
with ZipFile(out,'w',ZIP_DEFLATED) as z:
    for p in files+[manifest_file]:z.write(p,ROOT.name+'/'+str(p.relative_to(ROOT)).replace('\\','/'))
print(f'{len(files)+1} files: {out}')
