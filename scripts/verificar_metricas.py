"""Audita os manifestos MD5 e reproduz o parser original e o corrigido."""
from pathlib import Path
from collections import Counter
import csv, re
root=Path(__file__).resolve().parents[1]
def read_hashes(path,original=False):
    lines=path.read_text(encoding="utf-8").splitlines()
    if original:
        return [l.strip().strip("[]").split(", ",1)[1].strip() for l in lines if ", " in l]
    return [m.group(1) for l in lines if (m:=re.search(r",\s*([a-fA-F0-9]{32})\]$",l))]
expected={"foremost":(153,97,115,56,0,2.62),"scalpel":(381,1,211,380,0,17.38),"dejavu":(212,205,7,7,0,5.97)}
rows=[]
p=root/"hashes/originalPathHash.txt"
invalid=[l for l in p.read_text(encoding="utf-8").splitlines() if ", " in l and not re.fullmatch(r"[a-fA-F0-9]{32}",l.strip().strip("[]").split(", ",1)[1].strip())]
print("Linhas com hash interpretado incorretamente pelo parser original:",len(invalid))
for original in (True,False):
    orig=set(read_hashes(p,original))
    assert len(orig)==212
    for name,exp in expected.items():
        c=Counter(read_hashes(root/f"hashes/{name}-recoveryPathHash.txt",original))
        found=orig & c.keys()
        observed=(sum(c.values()),len(found),len(orig)-len(found),sum(n for h,n in c.items() if h not in orig),sum(c[h]-1 for h in found))
        if original: assert observed==exp[:5],(name,observed,exp[:5])
        rows.append(["original" if original else "corrigido",name,len(orig),*observed,round(100*len(found)/len(orig),2),exp[5]])
        print(rows[-1])
with (root/"resultados/metricas.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f)
    w.writerow(["parser","ferramenta","originais_unicos","extraidos","recuperados_integrais","ausentes","nao_correspondentes","duplicados_de_originais","recuperacao_percentual","tempo_real_s"])
    w.writerows(rows)
print("Tempos transcritos das capturas; ambas as contagens recalculadas dos manifestos.")
