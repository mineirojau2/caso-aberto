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
3. **Loop de treino não implementado.** `distill/train.py` só monta o plano (`PLAN_ONLY`). Falta o treino (tokenização, treino, validação, checkpoints), a exportação e o registro do experimento (regra 8).
4. **Ficha do conjunto.** `docs/dataset_cards/` ainda não tem a ficha do lote real.
5. **Aprovação.** `docs/third_party.md` pede que se confirme se a aprovação do teacher de 2026-12-02 vale como a do fundador (regra 10). Para começar o treino, é preciso a aprovação explícita do Wagner sobre: quais lotes entram, se só aceitos, e o config.
6. **Branch.** A Fase 5 está em `claude/project-thread-5zq7sn`, PR não mergeado. Os ponteiros `.git` dos worktrees apontam para caminhos do Windows, então não consegui ver o estado do git daqui.

Próximo passo sugerido: Wagner confirma (a) o alvo do lote e se o lote de 12.252 pares entra; (b) se só os aceitos; (c) o config proposto. Com isso, o treino inicial pode ser escrito e rodado como um primeiro experimento reproduzível, marcado `SYNTHETIC` até haver resultado.
