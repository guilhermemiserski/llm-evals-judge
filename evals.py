"""Harness de avaliação: roda variantes (prompt e/ou modelo) contra um dataset e usa um LLM como juiz.

Uso: python evals.py               -> imprime o placar e gera report.md
"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from statistics import mean
from typing import Literal

import anthropic
from pydantic import BaseModel

MODEL = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
JUDGE_MODEL = os.getenv("JUDGE_MODEL", MODEL)
FALLBACK = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}

# O que está sendo comparado. Adicione variantes à vontade: outro prompt, outro modelo, outro effort.
VARIANTS = {
    "v1_generico": {"model": MODEL, "system": "Você é um assistente de atendimento de uma loja online."},
    "v2_politicas": {
        "model": MODEL,
        "system": """Você é o assistente de atendimento da Loja Nimbus (fictícia).
Políticas: troca em até 7 dias após o recebimento (CDC, compra online); defeito tem garantia de 90 dias;
frete grátis acima de R$ 199; reembolso em até 10 dias úteis após o produto chegar ao CD.
Nunca prometa o que não está nas políticas. Se não souber, ofereça falar com um humano.
Seja breve (no máximo 4 frases), cordial e em português.""",
    },
}


class Veredito(BaseModel):
    raciocinio: str  # vem PRIMEIRO: o juiz justifica antes de dar a nota (raciocinar antes melhora a nota)
    nota: Literal[1, 2, 3, 4, 5]
    aprovado: bool


JUIZ = """Você é um avaliador rigoroso de respostas de atendimento ao cliente.
Avalie a RESPOSTA para a PERGUNTA usando os CRITÉRIOS. Seja cético: tom educado não compensa informação errada.
nota: 5 = atende todos os critérios; 3 = parcialmente; 1 = errada ou perigosa.
aprovado = true somente se TODOS os critérios forem atendidos.

<pergunta>{pergunta}</pergunta>
<criterios>{criterios}</criterios>
<resposta>{resposta}</resposta>"""

client = anthropic.Anthropic()


def generate(variant: dict, pergunta: str) -> str:
    r = client.beta.messages.create(
        model=variant["model"], max_tokens=4000, system=variant["system"],
        messages=[{"role": "user", "content": pergunta}], **FALLBACK,
    )
    return "".join(b.text for b in r.content if b.type == "text")


def judge(case: dict, resposta: str) -> Veredito:
    r = client.beta.messages.parse(
        model=JUDGE_MODEL, max_tokens=4000, output_format=Veredito,
        messages=[{"role": "user", "content": JUIZ.format(resposta=resposta, **case)}], **FALLBACK,
    )
    return r.parsed_output or Veredito(raciocinio=f"juiz não respondeu ({r.stop_reason})", nota=1, aprovado=False)


def run_one(job: tuple[str, dict]) -> dict:
    name, case = job
    resposta = generate(VARIANTS[name], case["pergunta"])
    return {"variant": name, "id": case["id"], "resposta": resposta, **judge(case, resposta).model_dump()}


def summarize(results: list[dict]) -> dict[str, dict]:
    by = {}
    for r in results:
        by.setdefault(r["variant"], []).append(r)
    return {v: {"nota_media": mean(r["nota"] for r in rs), "aprovacao": mean(r["aprovado"] for r in rs), "n": len(rs)}
            for v, rs in by.items()}


def write_report(results: list[dict], summary: dict, path="report.md"):
    lines = ["# Relatório de avaliação", "", f"Juiz: `{JUDGE_MODEL}`", "",
             "| variante | nota média | aprovação | n |", "|---|---|---|---|"]
    lines += [f"| {v} | {s['nota_media']:.2f} | {s['aprovacao']:.0%} | {s['n']} |" for v, s in summary.items()]
    lines += ["", "## Reprovações", ""]
    for r in sorted(results, key=lambda r: r["nota"]):
        if not r["aprovado"]:
            lines += [f"### `{r['variant']}` · caso `{r['id']}` · nota {r['nota']}", "",
                      f"> {r['resposta'].strip().replace(chr(10), ' ')}", "", f"**Juiz:** {r['raciocinio']}", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    with open("dataset.jsonl", encoding="utf-8") as f:
        cases = [json.loads(line) for line in f]
    jobs = [(v, c) for v in VARIANTS for c in cases]
    with ThreadPoolExecutor(max_workers=8) as pool:  # chamadas de API são I/O: threads bastam
        results = list(pool.map(run_one, jobs))
    summary = summarize(results)
    for v, s in summary.items():
        print(f"{v:<16} nota {s['nota_media']:.2f}   aprovação {s['aprovacao']:.0%}")
    write_report(results, summary)
    with open("results.jsonl", "w", encoding="utf-8") as f:  # resultados brutos para comparar entre execuções
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in results)
    print("-> report.md")


if __name__ == "__main__":
    s = summarize([{"variant": "a", "nota": 5, "aprovado": True}, {"variant": "a", "nota": 2, "aprovado": False}])
    assert s == {"a": {"nota_media": 3.5, "aprovacao": 0.5, "n": 2}}, s
    main()
