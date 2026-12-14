import os
import sys
import hashlib
import argparse
from typing import List, Dict, Tuple
from datetime import datetime

# --- Configuration (Default Values) ---
DEFAULT_ORIGINAL_PATH = "./original_files"
DEFAULT_RECOVERY_PATH = "./recovery_files"
ORIGINAL_HASH_FILE_NAME = "originalPathHash.txt"
RECOVERY_HASH_FILE_NAME = "recoveryPathHash.txt"

# --- Helper Functions ---

def recursiveFileSearch(path: str, pathFileList: List[str] = []) -> None:
    """Recursively search for files in a directory and append full paths to pathFileList."""
    try:
        for item in os.listdir(path):
            full_path = os.path.join(path, item).replace("\\", "/")
            if os.path.isdir(full_path):
                recursiveFileSearch(full_path, pathFileList)
            elif os.path.isfile(full_path):
                pathFileList.append(full_path)
    except FileNotFoundError:
        print(f"Error: Directory not found: {path}")
    except Exception as e:
        print(f"An error occurred during directory traversal: {e}")

def get_file_hash(filepath: str, blocksize: int = 65536) -> str:
    """Calculates the MD5 hash of a file for speed."""
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as afile:
            buf = afile.read(blocksize)
            while len(buf) > 0:
                hasher.update(buf)
                buf = afile.read(blocksize)
        return hasher.hexdigest()
    except FileNotFoundError:
        return ""
    except Exception as e:
        print(f"Error reading file {filepath}: {e}")
        return ""

def generate_hash_file(search_path: str, output_file: str) -> List[str]:
    """Scans a path, calculates MD5 hashes, and saves them to a file."""
    print(f"Starting recursive search and hash generation for: {search_path}")
    all_files: List[str] = []
    recursiveFileSearch(search_path, all_files)

    if not all_files:
        print(f"No files found in {search_path}. Stopping hash generation.")
        return []

    print(f"Found {len(all_files)} files. Calculating hashes...")
    hashes_list: List[str] = []
    
    with open(file=output_file, mode="w") as f:
        for filepath in all_files:
            file_hash = get_file_hash(filepath)
            line = f"[{filepath}, {file_hash}]\n"
            f.write(line)
            hashes_list.append(file_hash)

    print(f"Hash file '{output_file}' generated successfully with {len(all_files)} entries.")
    return hashes_list

def load_hashes(hash_file_path: str) -> Tuple[Dict[str, str], List[str]]:
    """Loads a hash file and returns a dictionary (hash -> file_path) and a list of all hashes."""
    hashes_map: Dict[str, str] = {}
    hashes_list: List[str] = []
    
    try:
        print(f"Loading hashes from: {hash_file_path}")
        with open(file=hash_file_path, mode="r") as f:
            for l in f.readlines():
                stripped_line = l.strip()
                if stripped_line:
                    try:
                        content = stripped_line.strip('[]').split(', ', 1)
                        if len(content) == 2:
                            filepath = content[0].strip()
                            file_hash = content[1].strip()
                            
                            if file_hash:
                                if file_hash not in hashes_map:
                                    hashes_map[file_hash] = filepath
                                hashes_list.append(file_hash)
                    except Exception as e:
                        print(f"Skipping malformed line in hash file: {stripped_line} ({e})")
        print(f"Loaded {len(hashes_list)} hashes.")
        return hashes_map, hashes_list
        
    except FileNotFoundError:
        print(f"Error: Hash file not found: {hash_file_path}")
        return {}, []
    except Exception as e:
        print(f"An error occurred while reading the hash file: {e}")
        return {}, []

def compare_hashes(original_hashes_map: Dict[str, str], recovery_hashes_list: List[str]):
    """Compares recovery file hashes against original file hashes."""
    
    comparing = {"correct": 0, "copy": 0, "notExists": 0,
                 "unique_original_total": len(original_hashes_map),
                 "recovery_total": len(recovery_hashes_list)}
    
    found_hashes: Dict[str, int] = {}
    
    print("\nStarting hash comparison...")

    for recovery_hash in recovery_hashes_list:
        if recovery_hash in original_hashes_map:
            found_hashes[recovery_hash] = found_hashes.get(recovery_hash, 0) + 1
            
            if found_hashes[recovery_hash] == 1:
                comparing["correct"] += 1
            elif found_hashes[recovery_hash] > 1:
                comparing["copy"] += 1
        else:
            comparing["notExists"] += 1
            
    print("\n" + "=" * 40)
    print("      RELATÓRIO DE COMPARAÇÃO")
    print("=" * 40)
    
    unique_original_count = comparing["unique_original_total"]

    try:
        correct_percent = comparing["correct"] / unique_original_count * 100
        not_recovered = unique_original_count - comparing["correct"]
        not_recovered_percent = not_recovered / unique_original_count * 100
    except ZeroDivisionError:
        correct_percent = 0.0
        not_recovered = 0
        not_recovered_percent = 0.0

    try:
        copy_percent_of_recovery = comparing["copy"] / comparing["recovery_total"] * 100
    except ZeroDivisionError:
        copy_percent_of_recovery = 0.0
        
    print(f"Total de Arquivos Originais Únicos (por Hash): {unique_original_count}")
    print(f"Total de Arquivos Escaneados na Recuperação: {comparing['recovery_total']}")
    print("-" * 40)
    print(f"  Arquivos Recuperados Corretamente (Match Único):")
    print(f"    -> {comparing['correct']} arquivos ({correct_percent:.2f}%)")
    print(f"  Arquivos Originais FALTANDO (Não Recuperados):")
    print(f"    -> {not_recovered} arquivos ({not_recovered_percent:.2f}%)")
    print("-" * 40)
    print(f"  Arquivos Duplicados/Cópia no Set de Recuperação:")
    print(f"    -> {comparing['copy']} arquivos ({copy_percent_of_recovery:.2f}% dos recuperados)")
    print(f"  Arquivos Novos/Não-Originais no Set de Recuperação:")
    print(f"    -> {comparing['notExists']} arquivos")
    print("-" * 40)

def parse_arguments():
    """Configures and parses command-line arguments using argparse."""
    parser = argparse.ArgumentParser(
        description="Script para comparação de integridade de arquivos (hashes MD5).",
        epilog=f"""
Modos de Uso:
  1. Geração de Hash Original:
     python {os.path.basename(__file__)} -G -o /caminho/para/originais
     (O arquivo de hash será salvo como '{ORIGINAL_HASH_FILE_NAME}' no diretório atual.)

  2. Comparação de Hashes:
     python {os.path.basename(__file__)} -r /caminho/para/recuperados
     (Necessita que '{ORIGINAL_HASH_FILE_NAME}' exista. Gera '{RECOVERY_HASH_FILE_NAME}' e faz a comparação.)
        """, formatter_class=argparse.RawTextHelpFormatter)

    parser.add_argument('-o', '--original', type=str, default=DEFAULT_ORIGINAL_PATH,
                        help=f"Caminho da pasta dos arquivos ORIGINAIS. Padrão: '{DEFAULT_ORIGINAL_PATH}'")
    
    parser.add_argument('-r', '--recovery', type=str, default=DEFAULT_RECOVERY_PATH,
                        help=f"Caminho da pasta dos arquivos de RECUPERAÇÃO. Padrão: '{DEFAULT_RECOVERY_PATH}'")

    parser.add_argument('-G', '--generate', action='store_true',
                        help=f"Modo de GERAÇÃO. Cria o arquivo de hash original ('{ORIGINAL_HASH_FILE_NAME}') a partir do -o/--original.")

    if len(sys.argv) == 1:
        parser.print_help(sys.stderr)
        sys.exit(1)
        
    return parser.parse_args()

def _compute_metrics_for_report(original_hashes_map, recovery_hashes_list):
    """Calcula métricas para o relatório HTML, refletindo a lógica de comparação."""
    comparing = {'correct': 0, 'copy': 0, 'notExists': 0,
                 'unique_original_total': len(original_hashes_map),
                 'recovery_total': len(recovery_hashes_list)}
    found_hashes = {}
    for rh in recovery_hashes_list:
        if rh in original_hashes_map:
            found_hashes[rh] = found_hashes.get(rh, 0) + 1
            if found_hashes[rh] == 1:
                comparing['correct'] += 1
            else:
                comparing['copy'] += 1
        else:
            comparing['notExists'] += 1
    uo = comparing['unique_original_total']
    rt = comparing['recovery_total']
    not_recovered = max(uo - comparing['correct'], 0)
    return {**comparing, 'not_recovered': not_recovered,
            'correct_percent': (comparing['correct']/uo*100.0) if uo else 0.0,
            'not_recovered_percent': (not_recovered/uo*100.0) if uo else 0.0,
            'copy_percent_of_recovery': (comparing['copy']/rt*100.0) if rt else 0.0}

def _render_report_html(metrics, out_path='compare_report.html',
                        original_hash_file=ORIGINAL_HASH_FILE_NAME,
                        recovery_hash_file=RECOVERY_HASH_FILE_NAME):
    """Gera um dashboard HTML moderno e visualmente impactante."""
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    html = []
    def L(s): html.append(s)
    
    L('<!DOCTYPE html>')
    L('<html lang="pt-br">')
    L('<head>')
    L('<meta charset="UTF-8">')
    L('<meta name="viewport" content="width=device-width, initial-scale=1.0">')
    L('<title>Dashboard de Comparação de Arquivos</title>')
    L('<style>')
    L('* { margin: 0; padding: 0; box-sizing: border-box; }')
    L('body { font-family: "Segoe UI", Tahoma, Geneva, Verdana, sans-serif, Arial; background: linear-gradient(135deg, #8B1538 0%, #B8456D 40%, #A91E4A 70%, #6B1429 100%); min-height: 100vh; padding: 40px 20px; color: #333; }')
    L('.container { max-width: 1400px; margin: 0 auto; }')
    L('.header { background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(20px); border-radius: 24px; padding: 48px; margin-bottom: 32px; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3); text-align: center; border: 1px solid rgba(255, 255, 255, 0.3); }')
    L('.logo-container { margin-bottom: 24px; display: flex; justify-content: center; align-items: center; }')
    L('.logo-ufpe { height: 120px; width: auto; padding: 20px 40px; background: linear-gradient(135deg, #8B1538, #A91E4A); border-radius: 16px; box-shadow: 0 8px 24px rgba(139, 21, 56, 0.3); }')
    L('.header h1 { font-size: 3em; font-weight: 800; background: linear-gradient(135deg, #8B1538, #A91E4A); -webkit-background-clip: text; -webkit-text-fill-color: transparent; margin-bottom: 16px; letter-spacing: -1px; }')
    L('.subtitle { font-size: 1.1em; color: #64748b; font-weight: 400; }')
    L('.stats-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 24px; margin-bottom: 32px; }')
    L('@media (max-width: 900px) { .stats-grid { grid-template-columns: 1fr; } }')
    L('.card { background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(20px); border-radius: 20px; padding: 32px; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3); border: 1px solid rgba(255, 255, 255, 0.3); transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1); position: relative; overflow: hidden; }')
    L('.card::before { content: ""; position: absolute; top: 0; left: 0; right: 0; height: 4px; background: linear-gradient(90deg, #8B1538, #B8456D, #A91E4A); transform: scaleX(0); transition: transform 0.4s ease; }')
    L('.card:hover { transform: translateY(-8px) scale(1.02); box-shadow: 0 28px 80px rgba(0, 0, 0, 0.4); }')
    L('.card:hover::before { transform: scaleX(1); }')
    L('.card-title { font-size: 1.4em; font-weight: 700; color: #1e293b; margin-bottom: 24px; display: flex; align-items: center; gap: 12px; }')
    L('.card-title::before { content: ""; width: 8px; height: 8px; background: linear-gradient(135deg, #8B1538, #B8456D); border-radius: 50%; animation: pulse 2s ease-in-out infinite; }')
    L('@keyframes pulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.5; transform: scale(1.5); } }')
    L('.metric { display: flex; justify-content: space-between; align-items: center; padding: 16px 0; border-bottom: 1px solid rgba(0, 0, 0, 0.06); transition: all 0.3s ease; }')
    L('.metric:last-child { border-bottom: none; }')
    L('.metric:hover { padding-left: 8px; background: linear-gradient(90deg, rgba(139, 21, 56, 0.05), transparent); }')
    L('.metric-label { font-size: 1em; font-weight: 500; color: #475569; }')
    L('.metric-value { font-size: 1.15em; font-weight: 700; color: #1e293b; padding: 8px 20px; border-radius: 12px; background: linear-gradient(135deg, rgba(139, 21, 56, 0.08), rgba(184, 69, 109, 0.08)); }')
    L('.highlight { color: #8B1538; font-weight: 700; }')
    L('.success { color: #10b981; }')
    L('.warning { color: #f59e0b; }')
    L('.danger { color: #ef4444; }')
    L('.info-section { background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(20px); border-radius: 20px; padding: 40px; box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3); border: 1px solid rgba(255, 255, 255, 0.3); }')
    L('.section-title { font-size: 1.8em; font-weight: 700; color: #1e293b; margin-bottom: 24px; text-align: center; }')
    L('.info-list { list-style: none; padding: 0; }')
    L('.info-list li { padding: 12px 0; color: #475569; font-size: 1.05em; display: flex; align-items: start; gap: 12px; }')
    L('.info-list li::before { content: "→"; color: #8B1538; font-weight: bold; font-size: 1.2em; }')
    L('.progress-bar { height: 8px; background: rgba(0, 0, 0, 0.05); border-radius: 8px; overflow: hidden; margin: 16px 0; }')
    L('.progress-fill { height: 100%; background: linear-gradient(90deg, #8B1538, #B8456D, #A91E4A); border-radius: 8px; transition: width 1.5s cubic-bezier(0.4, 0, 0.2, 1); animation: slideIn 1.5s ease; }')
    L('@keyframes slideIn { from { width: 0%; } }')
    L('@keyframes fadeInUp { from { opacity: 0; transform: translateY(40px); } to { opacity: 1; transform: translateY(0); } }')
    L('.card, .info-section { animation: fadeInUp 0.8s ease forwards; }')
    L('.card:nth-child(1) { animation-delay: 0.1s; opacity: 0; }')
    L('.card:nth-child(2) { animation-delay: 0.2s; opacity: 0; }')
    L('.info-section { animation-delay: 0.3s; opacity: 0; }')
    L('code { background: rgba(139, 21, 56, 0.1); padding: 4px 8px; border-radius: 6px; font-family: "Courier New", monospace; color: #8B1538; font-weight: 600; }')
    L('@media (max-width: 768px) { .logo-ufpe { height: 80px; padding: 15px 30px; } .header h1 { font-size: 2em; } }')
    L('</style>')
    L('</head>')
    L('<body>')
    L('<div class="container">')
    L('<div class="header">')
    L('<div class="logo-container">')
    L('<img src="https://www.ufpe.br/image/company_logo?img_id=20911&t=1759176355719" alt="Logo UFPE" class="logo-ufpe">')
    L('</div>')
    L('<h1>Análise de Integridade de Arquivos</h1>')
    L(f'<p class="subtitle">Comparação MD5 Hash · Gerado em {now}</p>')
    L('</div>')
    
    L('<div class="stats-grid">')
    
    # Card 1: Visão Geral (incluindo arquivos de hash)
    L('<div class="card">')
    L('<div class="card-title">Visão Geral</div>')
    L(f'<div class="metric"><span class="metric-label">Arquivos Originais Únicos</span><span class="metric-value highlight">{metrics["unique_original_total"]}</span></div>')
    L(f'<div class="metric"><span class="metric-label">Arquivos Escaneados</span><span class="metric-value highlight">{metrics["recovery_total"]}</span></div>')
    L(f'<div class="metric"><span class="metric-label">Hash Original</span><span class="metric-value">{original_hash_file}</span></div>')
    L(f'<div class="metric"><span class="metric-label">Hash Recuperação</span><span class="metric-value">{recovery_hash_file}</span></div>')
    L('</div>')
    
    # Card 2: Resultados de Recuperação
    correct_pct = metrics["correct_percent"]
    L('<div class="card">')
    L('<div class="card-title">Resultados de Recuperação</div>')
    L(f'<div class="metric"><span class="metric-label">Recuperados com Sucesso</span><span class="metric-value success">{metrics["correct"]} ({correct_pct:.1f}%)</span></div>')
    L(f'<div class="progress-bar"><div class="progress-fill" style="width: {correct_pct}%"></div></div>')
    L(f'<div class="metric"><span class="metric-label">Não Recuperados</span><span class="metric-value danger">{metrics["not_recovered"]} ({metrics["not_recovered_percent"]:.1f}%)</span></div>')
    L(f'<div class="metric"><span class="metric-label">Duplicados</span><span class="metric-value warning">{metrics["copy"]} ({metrics["copy_percent_of_recovery"]:.1f}%)</span></div>')
    L(f'<div class="metric"><span class="metric-label">Novos/Não-originais</span><span class="metric-value">{metrics["notExists"]}</span></div>')
    L('</div>')
    
    L('</div>')
    
    # Seção de Informações
    L('<div class="info-section">')
    L('<h2 class="section-title">Como Reproduzir</h2>')
    L('<ul class="info-list">')
    L('<li>Gere os hashes originais usando <code>python compare_files.py -G -o /caminho/originais</code></li>')
    L('<li>Execute a comparação com <code>python compare_files.py -r /caminho/recuperados</code></li>')
    L(f'<li>Abra este relatório (<code>{out_path}</code>) em qualquer navegador moderno</li>')
    L('<li>Os hashes MD5 garantem verificação de integridade byte-a-byte dos arquivos</li>')
    L('</ul>')
    L('</div>')
    
    L('</div>')
    L('</body>')
    L('</html>')
    
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(html))
    return out_path

if __name__ == "__main__":
    args = parse_arguments()
    
    originalPath = args.original
    recoveryPath = args.recovery
    
    print("-" * 40)
    print(f"Caminho Original (-o): {originalPath}")
    print(f"Caminho Recuperação (-r): {recoveryPath}")
    print("-" * 40)

    if args.generate:
        print("--- MODO: GERAR HASHES ORIGINAIS (-G) ---")
        generate_hash_file(originalPath, ORIGINAL_HASH_FILE_NAME)
    else:
        print("--- MODO: COMPARAÇÃO DE HASHES ---")
        
        original_hashes_map, original_hashes_list = load_hashes(ORIGINAL_HASH_FILE_NAME)
        
        if not original_hashes_map:
            print(f"\nERRO: Não é possível prosseguir com a comparação.")
            print(f"O arquivo '{ORIGINAL_HASH_FILE_NAME}' está vazio ou não foi encontrado.")
            print("Execute o script com o parâmetro -G primeiro.")
            sys.exit(1)
            
        recovery_hashes_list = generate_hash_file(recoveryPath, RECOVERY_HASH_FILE_NAME)
        
        if not recovery_hashes_list:
            print(f"Não é possível prosseguir com a comparação. Nenhum arquivo encontrado em '{recoveryPath}'.")
            sys.exit(1)

        compare_hashes(original_hashes_map, recovery_hashes_list)
        
        try:
            _metrics_tmp = _compute_metrics_for_report(original_hashes_map, recovery_hashes_list)
            _out_html = _render_report_html(_metrics_tmp, out_path="compare_report.html")
            print(f"\n[OK] Relatório HTML gerado em: {_out_html}")
        except Exception as _e:
            print(f"\n[AVISO] Falha ao gerar relatório HTML: {_e}")