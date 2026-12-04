# Boca v0 na amostra fixa (200 pares)

Gera as respostas da Boca v0 (Qwen/Qwen2.5-0.5B-Instruct, revisão `7ae5576`, fp32, CPU,
greedy) nos mesmos 200 pares da amostra fixa (`sample_ids.jsonl`, seed 20261203) e escreve
`checks_boca_v0.jsonl` com as mesmas checagens de `checks_trained.jsonl` e `checks_base.jsonl`.

- Prompt: o da própria Boca (`build_messages` em `training/caso_training/dialogue/boca.py`,
  branch `claude/mind-learner-device-screen`, commit `d2b9a62`), copiado em
  `boca_v0_eval.py`. Não é o prompt do SFT.
- Checagens: as de `eval_sft/eval_sft_validation.py`, sem mudança.
- Decodificação: greedy, `max_new_tokens=120` (igual ao harness do SFT, para que as taxas de
  truncamento sejam comparáveis).
- Dois arquivos de validação, unidos por `pair_id`: o `validation_chat.jsonl` (texto do SFT e
  resposta de referência) e o `train_combined_..._.validation.jsonl` (ato, emoção e falante, que
  o chat não tem). A tela confere que os ids são iguais e que as mensagens de usuário batem.
- Papel do personagem: lido do prompt de sistema ("Você é Lia, motorista na ..."), porque o par
  não guarda o campo `role`. A tela confere isso para os 200 pares antes de liberar Iniciar.

## Abrir a tela

Ao abrir, a tela só lê e confere os arquivos e o modelo. Ela não carrega nada e não gera nada.
A geração começa só quando se aperta **Iniciar**.

```
python tools/boca_v0_eval/screen.py --root "<pasta que tem models\>" --val "<...\validation_chat.jsonl>" --struct "<...\train_combined_seeds0_to_100500.validation.jsonl>"
```

Saídas, em `models/eval_SYNTHETIC_sft_combined_split_v0/`:
- `checks_boca_v0.jsonl`: uma linha por par, no formato de `checks_trained.jsonl`.
- `replies_boca_v0.jsonl`: as respostas, para a coluna Boca v0 da tela de comparação.

## Testes

```
python -m unittest discover -s tools/boca_v0_eval/tests -t tools/boca_v0_eval/tests
```

Os testes usam pares sintéticos. Não carregam o modelo nem o torch.
