<div align="center">

# ⚖️ LLM Evals com LLM-as-Judge

**Pare de avaliar prompt no olho. Compare variantes de prompt e de modelo com um dataset, um juiz automático e um relatório.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Claude](https://img.shields.io/badge/Claude-structured_outputs-D97757)
![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic)
![License](https://img.shields.io/badge/license-MIT-green)

</div>

---

## 💡 O problema

Você mudou o prompt e "pareceu melhor". Melhorou mesmo? Piorou em algum caso que você não testou?

Em times que colocam LLM em produção, **evals são o equivalente aos testes automatizados**. Este repositório é um harness mínimo e completo:

```mermaid
flowchart LR
    D[(dataset.jsonl<br/>pergunta + critérios)] --> G
    V[variantes<br/>prompt · modelo] --> G[gerar respostas]
    G --> J[⚖️ juiz LLM<br/>structured output]
    J --> R[📊 report.md<br/>placar + reprovações]
```

## 🚀 Como rodar

```bash
git clone https://github.com/guilhermemiserski/llm-evals-judge && cd llm-evals-judge
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...

python evals.py
```

```text
v1_generico      nota 2.90   aprovação 30%
v2_politicas     nota 4.70   aprovação 90%
-> report.md
```
<sub>(números ilustrativos: rode para ver os seus)</sub>

O `report.md` mostra o placar e, para cada reprovação, a resposta e a justificativa do juiz. É ali que aparecem os insights ("v1 inventou um cupom de desconto").

## ✍️ Como adaptar ao seu caso

1. Edite `dataset.jsonl`: cada linha tem uma `pergunta` e os `criterios` de uma boa resposta.
2. Edite `VARIANTS` em `evals.py`: outro prompt, outro modelo (`claude-sonnet-5-5`, `claude-haiku-5-5`...), o que quiser comparar.
3. Rode, leia as reprovações, ajuste, rode de novo.

## 🧠 O que você aprende lendo este código

| Conceito | Onde ver | Por que importa |
|---|---|---|
| **Eval-driven development** | estrutura geral | Mudar prompt sem eval é refatorar sem testes. |
| **Critérios por caso** | `dataset.jsonl` | Rubricas específicas ("não inventa cupom") são muito mais confiáveis que "a resposta é boa?". |
| **Casos adversariais** | `desconto_inventado`, `dados_sensiveis`, `fora_escopo` | Os casos que quebram o produto quase nunca são o caminho feliz. |
| **LLM-as-judge** | `JUIZ` + `judge()` | Avaliar texto livre em escala, com justificativa auditável. |
| **Raciocínio antes da nota** | ordem dos campos em `Veredito` | O juiz escreve a justificativa *antes* da nota, o que deixa a nota mais consistente. |
| **Structured outputs** | `messages.parse(output_format=Veredito)` | O veredito chega validado (`nota` só pode ser 1 a 5). Nada de parsear "Nota: 4/5" com regex. |
| **Concorrência de I/O** | `ThreadPoolExecutor` | Chamadas de API esperam rede: threads da stdlib aceleram ~8x sem asyncio. |
| **Resultados versionáveis** | `results.jsonl` | Guardar os resultados brutos permite comparar execuções e detectar regressão. |

## ⚠️ Armadilhas conhecidas do LLM-as-judge

- **Autopreferência:** um modelo tende a favorecer respostas do próprio modelo. Use `JUDGE_MODEL` diferente do candidato quando comparar modelos.
- **Verbosidade:** juízes gostam de respostas longas. Critérios explícitos de brevidade (caso `brevidade`) ajudam.
- **Calibre o juiz:** rotule à mão uns 20 casos e confira se o juiz concorda com você antes de confiar no placar.

## 🔭 Próximos passos

- [ ] Rodar cada variante N vezes e reportar intervalo de confiança
- [ ] Medir a concordância juiz × humano (Cohen's kappa)
- [ ] Rodar no CI a cada PR que mexe em prompt e falhar se a aprovação cair
- [ ] Registrar custo e latência por variante

## 📄 Licença

MIT
