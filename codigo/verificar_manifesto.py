"""Confere bytes do pacote distribuido; executar antes de regenerar saidas."""
from pathlib import Path
import hashlib,sys
root=Path(__file__).resolve().parents[1]
bad=[];total=0
for line in (root/'MANIFEST.sha256').read_text(encoding='utf-8').splitlines():
 expected,name=line.split('  ',1);p=(root/name).resolve()
 if not p.is_relative_to(root.resolve()):raise ValueError('Caminho fora do artefato')
 total+=1
 if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:bad.append(name)
if bad:
 print('DIVERGENCIAS:',*bad,sep='\n');sys.exit(1)
print('Manifesto: APROVADO;',total,'arquivos conferidos')
