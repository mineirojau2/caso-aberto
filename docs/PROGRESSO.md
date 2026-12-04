# Progresso do projeto Caso Aberto

Documento vivo. Quem entrar no projeto deve ler este arquivo primeiro para saber em que pé estamos. Quando algo avançar, atualize aqui na mesma PR.

Última atualização: 2026-12-04.

## Feito

### Dados
- Lotes 01 e 03 combinados em `train_combined_seeds0_to_100500`: 57,5 MB no total, com stats em `train_combined_seeds0_to_100500.stats.json`.
- Arquivo antigo de 12 mil linhas: passou pelo filtro (`train_filtered_seeds00000`, 49,7 MB, com stats).
- Divisão por caso, seed 20261203, em `split_by_case_seed20261203/`: 11.220 pares de treino e 1.238 de validação, 368 casos na validação.

### Treino SFT
- Base: Qwen/Qwen2.5-0.5B-Instruct, revisão `7ae557604adf67be50417f59c2c2f167def9a775`.
- Config: 2 épocas, 1404 passos, lr 2e-5, batch 16, max_seq_len 1024, seed 20261203.
- Concluído em CUDA, 4851 s (~81 min).
- Perda de validação: época 1 = 1,0006 (run.json) ou 1,0003 (summary.md, a conferir). Época 2 = **0,9719**, escolhida.
- Perda de treino final: 0,5658.
- Pasta do modelo: `models/SYNTHETIC_sft_combined_split_v0/checkpoint_epoch_2`.
- sha256 de `model.safetensors` do checkpoint época 2: `27c0b3beded013747095d5f8aef1e817ebd87882cbb9dd63ca5e9aeda355d593`.

### Avaliação por amostra
- Amostra: 200 pares, 200 casos distintos, seed 20261203, decodificação gulosa até 120 tokens.
- Resultados (treinado / base):
  - vazio: 0% / 0%
  - truncado: 0% / 4,5%
  - lugar errado: 0% / 0%
  - ano errado: 0% / 0%
  - detetive tratado por tu/você: 6,0% / 8,0%
  - vocativo "senhor": 100% / 6,0%
  - linhas ou trechos duplicados: 0% / 6,5%
  - mais de 60 palavras: 0% / 4,0%
  - mais de 3 frases: 0% / 20,0%
  - média de palavras: 15,7 / 21,3
- Script: `eval_sft_validation.py`, rodado manualmente no PC, fora do repositório.
- Cartão do modelo: `/mnt/project-files/eval_sft/MODEL_CARD_SYNTHETIC_sft_combined_split_v0.md`.

### Decisões tomadas nesta etapa
- Avaliação feita por script manual no PC, sem nova sessão de PC para cada teste.
- Export GGUF não gerado (ver Decisões).

## Em aberto

- **Vocativo "senhor" em 100% das respostas do treinado.** Não investigado, a pedido do Wagner. Pode ser comportamento real ou efeito da regex. Antes de usar o modelo, checar.
- **Tratamento tu/você ao detetive em 6%** das respostas do treinado. A regra do prompt pede "o senhor".
- **Regra de sala completa não aplicada.** A checagem atual de lugar é por regex e não cobre a sala específica. Fica pendente.
- **Perda de época 1:** 1,0006 no run.json e 1,0003 no summary.md. Confirmar qual é a correta.
- **Dois arquivos de validação diferentes:** `train_combined_...validation.jsonl` (sha256 d7243088...) e `data/validation_chat.jsonl` (sha256 08522cc4...). Têm 1.238 pares cada, em formatos distintos. Confirmar que os pair_ids batem.
- **Runtime do jogo:** nenhum escolhido. Candidatos em `CLAUDE.md` seção 5: llama.cpp (GGUF), LiteRT/MediaPipe, ONNX Runtime GenAI, MLC LLM. A escolha é da Fase 1.
- **Export do modelo:** pendente até a escolha do runtime.
- **Engine e game:** `engine/` (Kotlin e C++) e `game/` (Flutter) ainda não existem neste repositório (ver `docs/STATUS.md`).

## PRs

| PR | Título | Estado |
|---|---|---|
| #64 | docs: dataset card for GPU batch seeds 100000 (SYNTHETIC) | aberta, não mesclada |
| #66 | docs: dataset card for batch_001_seeds00000 (stopped run) | mesclada |
| #67 | Dataset card and training screen for combined lotes 01 and 03 | mesclada |
| #68 | Add progress_status so distill training can start | aberta, não mesclada |

## Decisões

- **Não gerar GGUF agora.** O runtime do jogo ainda não foi escolhido (Fase 1). O checkpoint em safetensors é a origem para qualquer runtime. Se o llama.cpp for escolhido, a exportação sai daí.
- **O modelo não vai para o jogo sem resolver o vocativo e o tratamento tu/você**, ou sem uma decisão explícita de aceitar esses casos.
- **Dados e modelos ficam fora do Git** (conforme `CLAUDE.md`). Este arquivo registra caminhos e hashes, não os arquivos.
- **Sem treino novo** até o vocativo ser investigado.
