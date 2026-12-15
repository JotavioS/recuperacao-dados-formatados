# Recuperação de dados formatados por data carving

**Universidade de Pernambuco (UPE) — PPGEC**  
Disciplina: Arquitetura de Computadores Tolerantes a Falhas  
Prof. Sidney Lima | 14 de dezembro de 2026

**Equipe:** João Otávio Gurgel Souto; José Paulo da Silva Lima; Mércio Antônio Oliveira de Andrade.

Reprodução adaptada do capítulo 12 de *Segurança da Informação: Práticas de Laboratório*, com comparação de Foremost, Scalpel e Dejavu Forensics 2.0 (DF2).

## Resultados observados

| Métrica | Foremost | Scalpel | DF2 |
|---|---:|---:|---:|
| Originais únicos | 212 | 212 | 212 |
| Extraídos | 153 | 381 | 212 |
| Correspondências MD5 | 97 | 1 | 205 |
| Recuperação integral | 45,75% | 0,47% | 96,70% |
| Originais ausentes | 115 | 211 | 7 |
| Saídas sem correspondência | 56 | 380 | 7 |
| Duplicados de originais | 0 | 0 | 0 |
| Tempo real (s) | 2,62 | 17,38 | 5,97 |

Taxa de recuperação = originais únicos recuperados / 212. Os tempos correspondem a uma execução por ferramenta; não são médias. Saídas sem correspondência não implicam necessariamente falsos positivos. DF2 operou em modo estrutural, sem ML. Os resultados não demonstram superioridade universal.

## Arquivos

- [Relatórios HTML originais](resultados/) e [métricas CSV](resultados/metricas.csv).
- [Manifestos MD5 e SHA-256](hashes/), incluindo as saídas de cada recuperação.
- [Evidências reais](evidencias/) e log de conferência da cópia.
- [Configurações utilizadas](config/).
- [Comparador original](scripts/compare_files_report.py), fornecido na disciplina.
- [Relatório completo e PowerPoint](documentacao/).
- [Apresentação editável no Canva](https://www.canva.com/design/DAHdvmsM84g/edit).

## Protocolo experimental

Ambiente: Kali Linux 2026.3 em VirtualBox, mídia virtual de 1 GiB, FAT32, cluster 4096 B. Corpus: 212 PDFs, 34.844.740 bytes. Foram verificados 212 hashes da cópia antes da segunda formatação. A aquisição da partição de teste produziu 1.072.693.248 bytes e foi preservada contra escrita.

SHA-256 da imagem e da partição:
`7f5bf13e2872740929c1d4edc5f62a721310cefd8901bfe7a91f2ab9e0f1bf50`.

O relatório acadêmico documenta os comandos reais, a preparação, a aquisição e a análise. Para reproduzir, use exclusivamente uma mídia virtual dedicada, nunca um disco com dados reais. Os comandos destrutivos não devem ser executados sem verificar o dispositivo. Todas as ferramentas devem ler a mesma imagem.

- Foremost 1.5.7: filtro PDF.
- Scalpel 1.60: duas regras PDF originais CR/LF, modo REVERSE e teto 5.000.000 bytes.
- DF2: geometria FAT32 detectada, offset 2.113.536 B; extensão PDF manual (`%PDF-`, `%%EOF`, último marcador antes do próximo início reconhecido, CR/LF até 2 bytes, 64 MiB). `use_ml=False`. A ordem de importação de formats e carver foi ajustada sem alterar o código-fonte.

A auditoria MD5 foi realizada com o comparador da disciplina. O SHA-256 comprova a igualdade da aquisição no momento registrado. Uma imagem, um tipo de arquivo e uma execução por ferramenta; não há avaliação de fragmentação deliberada ou TRIM.

## Escopo e acesso

Repositório privado de trabalho acadêmico. A imagem bruta de aproximadamente 1 GiB, o corpus de PDFs, os arquivos recuperados e o código integral de terceiros não foram incluídos. Os manifestos preservam as referências necessárias para verificar os resultados; o material original permanece no ambiente local. Não há licença de redistribuição atribuída aos materiais de terceiros. Acesso e eventual publicação devem respeitar as permissões da disciplina e dos autores.

## Reauditoria dos resultados (correção do parser)

Durante a organização do repositório, foi identificada uma limitação em `load_hashes()` do comparador fornecido: `split(', ', 1)` usa a primeira vírgula seguida de espaço como separador. Seis nomes de originais continham esse separador no próprio caminho, fazendo com que seis chaves fossem interpretadas como texto em vez de MD5. A leitura do MD5 de 32 dígitos no final da linha corrige a comparação sem alterar os arquivos ou os manifestos originais.

| Ferramenta | Resultado original | Reauditoria corrigida | Ausentes corrigidos | Saídas sem correspondência corrigidas |
|---|---:|---:|---:|---:|
| Foremost | 97 (45,75%) | 103 (48,58%) | 109 | 50 |
| Scalpel | 1 (0,47%) | 1 (0,47%) | 211 | 380 |
| Dejavu DF2 | 205 (96,70%) | 211 (99,53%) | 1 | 1 |

Os HTML e as capturas da execução original permanecem inalterados como evidência histórica. Os valores corrigidos devem ser utilizados para a interpretação atual dos resultados. Não foi executado novo carving: a reauditoria usa os mesmos manifestos MD5 arquivados. As métricas das duas leituras estão em `resultados/metricas.csv` e são reproduzíveis com `python scripts/verificar_metricas.py`. A diferença DF2–Foremost permanece em 108 originais (50,94 p.p.).

## Comparadores corrigidos e relatórios de reauditoria

O comparador fornecido na disciplina permanece intacto em `scripts/compare_files_report.py`.
As versões corrigidas utilizam um núcleo compartilhado, validam o comprimento do hash e extraem o digest ao final da linha, preservando nomes que contêm vírgulas. Também aceitam manifestos no formato convencional hash + dois espaços + caminho.

- [Comparador MD5 corrigido](scripts/compare_files_report_md5_corrigido.py)
- [Comparador SHA-256 corrigido](scripts/compare_files_report_sha256_corrigido.py)
- Relatórios recalculados: [Foremost](resultados/foremost-md5-corrigido.html), [Scalpel](resultados/scalpel-md5-corrigido.html), [Dejavu](resultados/dejavu-md5-corrigido.html).

Reauditoria MD5 dos manifestos preservados (sem novo carving):

```bash
python scripts/compare_files_report_md5_corrigido.py --from-manifests --original-manifest hashes/originalPathHash.txt --recovery-manifest hashes/dejavu-recoveryPathHash.txt --html resultados/dejavu-md5-corrigido.html
```

Para SHA-256, gerar manifestos a partir dos bytes dos arquivos reais (não é possível converter MD5 em SHA-256):

```bash
python scripts/compare_files_report_sha256_corrigido.py -G -o /caminho/originais --suffix .pdf --original-manifest hashes/originais-sha256.txt
python scripts/compare_files_report_sha256_corrigido.py -r /caminho/recuperados --suffix .pdf --original-manifest hashes/originais-sha256.txt --recovery-manifest hashes/dejavu-sha256.txt --html resultados/dejavu-sha256.html
```

Repetir para cada ferramenta com caminhos de saída distintos. O teste automatizado cobre ambos os algoritmos, nomes com vírgulas, renomeação, duplicatas, ausências, saídas sem correspondência, manifestos inválidos e rejeição de algoritmos incompatíveis:

```bash
python -m unittest discover -s scripts -p "test_compare_core.py"
```

**Escopo:** os resultados experimentais corrigidos são MD5 (103, 1 e 211). A versão SHA-256 foi testada com arquivos sintéticos; a reauditoria SHA-256 dos arquivos recuperados reais ainda depende do acesso aos arquivos na VM Kali. Os hashes SHA-256 originais e da aquisição já arquivados não substituem os hashes das saídas recuperadas.
