"""Extrai os serviços municipais de urgência da cidade de São Paulo (UPA, PSM, PA, AMA e hospitais municipais).

Fonte: Prefeitura de São Paulo, SMS/CEInfo, "Relação dos Estabelecimentos e Serviços da SMS-SP por
Coordenadoria Regional de Saúde" (outubro/2026), convertida de PDF para texto com `pdftotext -layout`.
https://prefeitura.sp.gov.br/documents/d/saude/unid_munic_saude_super_outubro2026

Saída: data/processed/urgencia_sp.csv (tipo, nome, endereco, bairro, cep, telefone, regiao, supervisao)

Uso: python scripts/extrair_urgencia_sp.py caminho/unid.txt
"""
import re
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
# Supervisão técnica -> região usada no app (centro, norte, leste, sul, oeste).
REGIAO_STS = {"SÉ/ SANTA CECÍLIA": "centro", "IPIRANGA": "sul", "VILA MARIANA/ JABAQUARA": "sul",
              "MOOCA/ ARICANDUVA": "leste", "PENHA": "leste", "VILA PRUDENTE/ SAPOPEMBA": "leste"}
REGIAO_CRS = {"LESTE": "leste", "NORTE": "norte", "OESTE": "oeste", "SUDESTE": "sul", "SUL": "sul"}
TIPOS = [("UPA ", "upa"), ("PSM ", "psm"), ("PA ", "pa"), ("HOSPITAL MUNICIPAL ", "hm"), ("AMA/UBS", "ama"), ("AMA ", "ama")]


def main(txt: Path) -> None:
    linhas = [l.strip() for l in txt.read_text(encoding="utf-8").splitlines()]
    crs = sts = None
    regs = []
    for i, l in enumerate(linhas):
        if m := re.match(r"COORDENADORIA REGIONAL DE SAÚDE (\w+)", l):
            crs = m.group(1)
        elif m := re.match(r"SUPERVISÃO TÉCNICA DE SAÚDE (.+)", l):
            sts = m.group(1).strip()
        elif crs and sts:
            tipo = next((t for p, t in TIPOS if l.startswith(p)), None)
            if not tipo or "ESPECIALIDADES" in l or "MATERN" in l:
                continue
            end, cep = linhas[i + 1], linhas[i + 2]
            if not cep.startswith("CEP"):
                continue
            logr, _, bairro = end.rpartition(" - ")
            tel = re.search(r"Fone:\s*([\d\- /]+)", cep)
            regs.append({"tipo": tipo, "nome": l, "endereco": logr or end, "bairro": bairro,
                         "cep": re.search(r"CEP:\s*([\d\-]+)", cep).group(1),
                         "telefone": ("(11) " + tel.group(1).split("/")[0].strip()) if tel else "",
                         "regiao": REGIAO_STS.get(sts, REGIAO_CRS[crs]), "supervisao": sts.title()})
    d = pd.DataFrame(regs).drop_duplicates("nome")
    d.to_csv(RAIZ / "data/processed/urgencia_sp.csv", index=False)
    print(d.groupby(["regiao", "tipo"]).size().unstack(fill_value=0))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
