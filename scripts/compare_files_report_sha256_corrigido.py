#!/usr/bin/env python3
"""Auditoria de recuperacao por hash, sem dependencias externas."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import new
from html import escape
from pathlib import Path
import re
import sys

def load_hashes(path, algorithm):
    length = new(algorithm).digest_size * 2
    legacy = re.compile(r"^\[(.*),\s*([0-9a-fA-F]{%d})\]$" % length)
    standard = re.compile(r"^([0-9a-fA-F]{%d}) [ *](.+)$" % length)
    entries = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        m = legacy.fullmatch(line)
        if m:
            name, digest = m.groups()
        else:
            m = standard.fullmatch(line)
            if not m:
                raise ValueError(f"{path}:{number}: manifesto invalido para {algorithm}")
            digest, name = m.groups()
        entries.append((name, digest.lower()))
    return entries

def generate_hashes(directory, output, algorithm, suffix=None):
    directory, output = Path(directory), Path(output)
    if not directory.is_dir():
        raise ValueError(f"Diretorio inexistente: {directory}")
    if output.resolve().is_relative_to(directory.resolve()):
        raise ValueError("O manifesto deve ficar fora do diretorio auditado")
    entries = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        if suffix and path.suffix.lower() != suffix.lower():
            continue
        name = path.relative_to(directory).as_posix()
        if "\n" in name or "\r" in name:
            raise ValueError("Nome com quebra de linha nao suportado")
        h = new(algorithm)
        with path.open("rb") as f:
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        entries.append((name, h.hexdigest()))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(f"[{name}, {digest}]\n" for name, digest in entries), encoding="utf-8")
    return entries

def compare(original, recovery):
    originals = {digest for _, digest in original}
    if not originals:
        raise ValueError("Manifesto original vazio")
    counts = Counter(digest for _, digest in recovery)
    found = originals & counts.keys()
    return dict(originais=len(originals), extraidos=len(recovery),
                recuperados=len(found), ausentes=len(originals-found),
                duplicados=sum(counts[h]-1 for h in found),
                nao_correspondentes=sum(n for h,n in counts.items() if h not in originals),
                taxa=100*len(found)/len(originals))

def render_report(metrics, output, algorithm, original, recovery):
    labels = dict(originais="Originais unicos", extraidos="Arquivos extraidos",
        recuperados="Recuperados integralmente", ausentes="Originais ausentes",
        duplicados="Duplicados de originais", nao_correspondentes="Sem correspondencia",
        taxa="Taxa de recuperacao (%)")
    cards = "".join(f'<article><span>{labels[k]}</span><strong>{v:.2f}</strong></article>' if k=="taxa"
                    else f'<article><span>{labels[k]}</span><strong>{v}</strong></article>'
                    for k,v in metrics.items())
    now = datetime.now(timezone.utc).isoformat()
    body = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Auditoria {algorithm.upper()}</title><style>
body{{font:18px system-ui;background:#f3f5f8;color:#13243b;margin:0;padding:40px}}
main{{max-width:1000px;margin:auto}}h1{{color:#16384f}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}}
article{{background:white;border:1px solid #dce2e8;border-radius:12px;padding:24px}}
strong{{display:block;font-size:36px;margin-top:10px}}small{{overflow-wrap:anywhere}}
progress{{width:100%;height:24px;accent-color:#16384f}}</style></head><body><main>
<h1>Auditoria de recuperacao — {algorithm.upper()}</h1>
<p>Comparacao por hash de conteudo; gerado em {now} (UTC).</p>
<div class="grid">{cards}</div><p>Recuperacao integral</p>
<progress max="100" value="{metrics['taxa']}"></progress>
<p><small>Manifesto original: {escape(str(original))}<br>Manifesto recuperado: {escape(str(recovery))}</small></p>
<p>Taxa = hashes originais unicos encontrados / hashes originais unicos.
Sem correspondencia nao significa necessariamente falso positivo. Igualdade de hash e evidencia de integridade, nao prova absoluta de identidade.</p>
</main></body></html>"""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(body, encoding="utf-8")

def main(algorithm):
    suffix = "" if algorithm=="md5" else "_sha256"
    p = argparse.ArgumentParser(description=f"Comparador corrigido de arquivos ({algorithm.upper()})")
    p.add_argument("-G", "--generate", action="store_true")
    p.add_argument("-o", "--original", default="./original_files")
    p.add_argument("-r", "--recovery", default="./recovery_files")
    p.add_argument("--original-manifest", default=f"originalPathHash{suffix}.txt")
    p.add_argument("--recovery-manifest", default=f"recoveryPathHash{suffix}.txt")
    p.add_argument("--from-manifests", action="store_true", help="Auditar manifestos existentes sem gerar novos hashes")
    p.add_argument("--suffix", help="Filtrar extensao ao gerar manifestos, ex.: .pdf")
    p.add_argument("--html", default=f"compare_report{suffix}_corrigido.html")
    a = p.parse_args()
    try:
        outputs = [Path(x).resolve() for x in (a.original_manifest,a.recovery_manifest,a.html)]
        if len(set(outputs)) != 3:
            raise ValueError("Manifestos e relatorio devem ter caminhos distintos")
        if a.generate:
            if a.from_manifests:
                raise ValueError("-G e --from-manifests sao incompativeis")
            entries = generate_hashes(a.original,a.original_manifest,algorithm,a.suffix)
            if not entries:
                raise ValueError("Nenhum original encontrado")
            print(f"{len(entries)} hashes {algorithm.upper()} gerados")
            return 0
        original = load_hashes(a.original_manifest,algorithm)
        recovery = (load_hashes(a.recovery_manifest,algorithm) if a.from_manifests
                    else generate_hashes(a.recovery,a.recovery_manifest,algorithm,a.suffix))
        metrics = compare(original,recovery)
        render_report(metrics,a.html,algorithm,a.original_manifest,a.recovery_manifest)
        for key,value in metrics.items():
            print(f"{key}: {value:.2f}" if key=="taxa" else f"{key}: {value}")
        print(f"HTML: {a.html}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"ERRO: {exc}",file=sys.stderr)
        return 1

if __name__ == '__main__':
    raise SystemExit(main('sha256'))
