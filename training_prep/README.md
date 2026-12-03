# training_prep

Ferramentas e planos para o treino inicial do micro-modelo (Fase 5). Nada aqui treina, apaga ou move arquivos de outros worktrees, e nada foi commitado.

## 1. União de lotes: `merge_batches.py`

Une lotes de pares (`batch_*.jsonl`) em um arquivo só, com proveniência, e mantém um par por `(seed, speaker)`. Uma seed de caso tem vários pares de propósito (um por suspeito), então a chave não é só a seed.

- Cada linha original fica igual e ganha `provenance`: arquivo de origem, SHA-256 do arquivo, número da linha, `pair_version`, `teacher` e, se existir, o `.stats.json` ao lado (marcador e SHA-256).
- Duplicata: fica a primeira ocorrência, na ordem em que os arquivos são passados. Todas as outras vão para `duplicates_dropped` no manifesto, com a origem e se o conteúdo é idêntico.
- `--accepted-only` tira os rejeitados. `--sft-out` gera o formato de `caso_training.distill.format` (só aceitos).
- `--skip-partial-tail` ignora uma última linha incompleta (lote ainda sendo escrito). Qualquer outra linha inválida para o script.
- `--require-single-version` falha se a saída misturar versões do gerador.
- Saída determinística; escreve por arquivo temporário; não sobrescreve sem `--overwrite`.

Uso:

```
python3 merge_batches.py LOTE1.jsonl LOTE2.jsonl --out merged.jsonl --manifest merged.manifest.json \
    --accepted-only --sft-out merged_sft.jsonl --require-single-version
```

Testes (14, só biblioteca padrão):

```
python3 -m unittest discover -s tests
```

Resultado: 14 testes passam. Teste manual com dois pedaços reais do lote de 2026-12-02 (60 linhas cada, 30 de sobreposição, em pasta de trabalho separada): 120 linhas lidas, 90 escritas, 30 duplicatas removidas, todas com conteúdo idêntico, versão 0.14 e um só teacher. Uma última linha cortada deu erro sem a flag e foi ignorada com ela.

## 2. Treino inicial: o que existe e o que falta

Existe: `sft_v0_config.proposal.json`, que passa na validação de `caso_training.distill.train.load_config` (base `Qwen/Qwen2.5-0.5B-Instruct` no commit `7ae5576…`, já registrado em `docs/third_party.md`). Os valores de treino (taxa, épocas, lote, semente, validação) são uma proposta minha, não aprovada.

Falta, antes de qualquer treino:

1. **Lote em andamento.** `training/data_gen/runs/batch_001_seeds00000_20261202-171540.jsonl` (no worktree `wt-mc00zf-port`) tem 12.252 pares, 3.055 seeds, `pair_version` 0.14, teacher Q6_K, 10.563 aceitos (86%). Ainda está sendo escrito (última alteração às 09:59 de hoje). Não tem `.stats.json`, não está na tabela de lotes de `docs/third_party.md`, e o nome não tem marcador `SYNTHETIC` (regra 1). Não sei dizer, pelos arquivos, por que passou de 1.000 pares; precisa de explicação do Wagner.
2. **Versão do `pairs.py`.** A versão 0.14 está só no worktree `wt-mc00zf-port`. Os arquivos `REVIEW_*.patch` na raiz vão só até a versão 0.3, então as mudanças de 0.4 a 0.14 não foram revisadas por diff; estão descritas em `docs/third_party.md`. O worktree de teatro (`wt-mc00zf`) está em 0.3.
3. **Loop de treino: escrito, não executado.** `distill_train.py` valida config e manifesto, grava `plan.json` (`PLAN_ONLY`) e só treina com `--execute --approval-ref REF` numa pasta com `SYNTHETIC`, `SAMPLE` ou `FULL` no nome. Falta: exportação e registro do experimento (regra 8).
4. **Ficha do conjunto.** `make_dataset_card.py` gera a ficha a partir do manifesto (números do manifesto, não digitados). Ainda não foi gerada para o lote real, porque o lote continua sendo escrito.
5. **Aprovação.** `docs/third_party.md` pede que se confirme se a aprovação do teacher de 2026-12-02 vale como a do fundador (regra 10). Para começar o treino, é preciso a aprovação explícita do Wagner sobre: quais lotes entram, se só aceitos, e o config.
6. **Branch.** A Fase 5 está em `claude/project-thread-5zq7sn`, PR não mergeado. Os ponteiros `.git` dos worktrees apontam para caminhos do Windows, então não consegui ver o estado do git daqui.

Próximo passo sugerido: Wagner confirma (a) o alvo do lote e se o lote de 12.252 pares entra; (b) se só os aceitos; (c) o config proposto. Com isso, o treino inicial pode ser escrito e rodado como um primeiro experimento reproduzível, marcado `SYNTHETIC` até haver resultado.

## 3. Loop de treino e ficha (nova)

- `distill_train.py`: lê `sft_v0_config.proposal.json`, valida, confere `merged_sft.jsonl` contra o manifesto (sha256, contagem, só aceitos, uma versão, sem lote parcial, teste = 5%, nenhum par de teste no treino) e grava `plan.json`. Sem `--execute` não treina e não baixa pesos. Com `--execute --approval-ref REF`, treina só numa pasta com marcador; a perda conta só os tokens da fala do teacher; pares acima de `max_seq_len` são descartados e contados.
- `make_dataset_card.py`: gera a ficha (`SYNTHETIC`) a partir do manifesto. Campos que nenhum arquivo traz (aprovação do teacher, commit do pipeline, semente, revisão humana) saem como "not recorded" a menos que sejam passados na linha de comando.

Uso do loop (depois que o lote terminar):

```
python3 merge_batches.py BATCH.jsonl --out merged.jsonl --manifest merged.manifest.json --accepted-only \
    --sft-out merged_sft.jsonl --test-out merged_test.jsonl --test-fraction 0.05 --require-single-version
python3 distill_train.py --config ../sft_v0_config.proposal.json --sft merged_sft.jsonl \
    --manifest merged.manifest.json --test merged_test.jsonl --out-dir runs/SYNTHETIC_sft_v0
python3 make_dataset_card.py --manifest merged.manifest.json --name sft_v0 --batch BATCH.jsonl \
    --out ../docs/dataset_cards/SYNTHETIC_sft_v0.md
```

Testes (28 ao todo, com os 14 do merge): `python3 -m unittest discover -s tests`. Os testes do loop usam um tokenizador falso e não importam torch.

## 4. Tela do lote na GPU: `gpu_batch_screen.py`

Tela tkinter (biblioteca padrão) para rodar **manualmente** um lote de pares na GPU. Mostra teacher, commit do teacher, versão dos pares, seed inicial, tamanho do lote, pastas de entrada e saída, status, aceitos e rejeitados. O botão **Iniciar lote** pede confirmação e só roda se a pasta de saída estiver vazia (ou não existir). Ao terminar, copia os arquivos novos do lote para a pasta de saída e confere cada cópia por SHA-256.

- Configuração em `gpu_batch.config.json`: teacher **Q6_K** (Qwen2.5-7B-Instruct-GGUF, decisão de 2026-12-02). O commit `bb5d59e` é de um commit do repositório Hugging Face `Qwen/Qwen2.5-7B-Instruct-GGUF`, não deste repositório git.
- Pendente no PC: o `progress_app.py` do gerador (fora deste repositório) ainda diz `Q4_K_M` no rótulo e no caminho dos arquivos GGUF. Precisa ser trocado para Q6_K antes de um lote real; a tela não altera isso.
- O gerador (`caso_training.data_gen.progress_app`) grava em `training/data_gen/runs/`. A tela não muda esse caminho: ela copia o resultado para a pasta de saída.
- Não inicia sozinha, não treina e não faz commit.

Uso (PowerShell, com o branch que contém esta tela):

```
python gpu_batch_screen.py --training-dir "$env:USERPROFILE\.gemini\antigravity\scratch\caso-aberto\caso-aberto-repo\training" --out-dir "$env:USERPROFILE\.gemini\antigravity\scratch\caso-aberto\lotes_gpu\lote_01"
```

Testes: `python3 -m unittest discover -s tests` (helpers; a janela não é testada sem tela).
