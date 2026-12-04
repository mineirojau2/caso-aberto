# Progresso do projeto Caso Aberto

Documento vivo. Quem entrar no projeto deve ler este arquivo primeiro para saber em que pé estamos. Quando algo avançar, atualize aqui na mesma PR.

**Última atualização:** 2026-12-04, com a coluna do SFT v0 `gpu_full` na tabela de comparação da Fase 5 (PR sem merge; ver a seção Fase 5). Auditoria anterior: ( CLAUDE.md, todos os `.md` do repositório `main`, lista de PRs no GitHub e leitura somente leitura das pastas do PC).

**Fontes usadas nesta auditoria**

- `CLAUDE.md` (541 linhas; a cópia do PC tem o mesmo tamanho, 39.476 bytes).
- Repositório `main` em `bf47dfc` (merge da PR #69): `README.md`, `docs/*.md`, `docs/decisions/`, `docs/dataset_cards/`, `docs/measurements/`, `training/reports/`, `engine/*/README.md`, `game/README.md`, `tools/*/README.md`, `training/stt_eval/README.md`, `training_prep/README.md`.
- PC (`C:\Users\ps3le\.gemini\antigravity\scratch\caso-aberto`, leitura apenas): `docs/STATUS.md`, `docs/setup_pc.md`, `models/`, `training_prep/`, `lotes_gpu/`, `split_by_case_seed20261203/`. As cópias de trabalho (`wt-*`, `pr63-gpu-screen`, `caso-cbp75`, `caso-aberto-repo`) foram listadas, mas não tratadas como fonte separada.
- PRs do GitHub: 69 PRs (1 a 69), com estado e data de mescla.

**Como ler a legenda de estado:** "Feito" = há código, documento ou resultado real no repositório ou no PC. Nada aqui é resultado de aparelho físico, salvo onde o texto disser. Marcas: `SYNTHETIC` (dados ou modelos gerados pelo professor), `SAMPLE`, `EMULATOR`.

---

## Feito

Ordem do CLAUDE.md. Datas são as de mescla da PR (ou de abertura, se ainda aberta).

### Fase 0: fundação

- Estrutura de pastas, `Makefile`, CI (`engine.yml`, `game.yml`, `training.yml`, `emulator.yml`, `emulator-text.yml`), esquemas `schemas/` v0.1 com testes. PRs #1 a #6, 30/11/2026.
- Projeto Android `engine/`, Flutter `game/`, Python `training/`: existem e compilam no CI.
- `docs/STATUS.md` do PC diz que o fundador aprovou a Fase 0 em 03/12/2026. O `main` ainda diz que a Fase 1 está em curso.
- **Critério "pronto quando" não comprovado:** o app `sample` rodar num aparelho físico e mostrar a mensagem vinda do C++. Não há registro disso.

### Fase 1: bancada de medição e escolha de runtimes (em andamento)

- Bancada em `bench/` (`caso_bench`, `import`, `run`), 21 testes. PRs #7 a #10 (30/11). Caminho sem USB (ADR 0003): modo bancada no app, com exportação de arquivo. PRs #8 a #10 (30/11).
- Cenário compartilhado `bench/scenarios/standard_session_v1.json`. Medição real: 3 repetições `SELF_REPORTED` em Xiaomi 220333QL, em 30/11/2026, com memória, temperatura e bateria, **sem latência**. PR #63 (mesclada em 03/12). Registro em `docs/measurements/2026-11-30-xiaomi-220333ql-bench-import.md`.
- Spikes com licença e medição de uma sessão: VAD (PRs #11 a #14, #35), llama.cpp (#25), whisper.cpp (#26, #31, #38, #49), Piper (#27, #32), pipeline no Android (#36, #37), emulador (#39). Sessão 1 de medição (PR #35, mesclada em 01/12, apesar do título "no merge"). A PR #71 (04/12) reverteu o arquivo `docs/measurements/2026-12-01-xiaomi-220333ql-session1.md` do `main`.
- Licenças registradas em `docs/third_party.md` (PRs #12, #18 a #24, #47). Piper e espeak-ng são GPL-3.0; o fundador decidiu uso só interno (PR #24, 01/12).
- ADR 0006 (runtime de LLM) **aceito** em 04/12/2026: llama.cpp com GGUF. ADRs 0002, 0004 e 0005 seguem **propostos**, sem escolha.

### Fase 2: Ouvido (parcial)

- Roteiro de 300 perguntas em pt-BR, gravador com consentimento por versão e hash, WAV e manifesto, ferramenta de WER com intervalos de confiança (PR #44, 01/12). Números em pt-BR antes do WER (PR #46).
- Whisper q5_1 e segunda sessão de gravação (PR #49, 01/12). Ajuste de decodificação registrado em `docs/measurements/2026-12-01-stt-whisper-tuning-session2.md`.
- Gravação dos voluntários: **nenhuma**. WER em gravações reais: **nenhum**.

### Fase 3: Mundo (aprovação pendente)

- Gerador simbólico de `CaseSpec` com semente, verificador (linha do tempo, culpado único, solucionabilidade), tabela da verdade e fiscal, em Python (`training/caso_training/world/`). PR #40, mesclada em 01/12.
- Lote de 10.000 casos: **10.000 de 10.000 passaram** (`training/reports/SYNTHETIC_world_batch_10000_FULL_RUN.md`). É `SYNTHETIC`. O resultado vem da construção do gerador, o que `docs/STATUS.md` reconhece.
- 45 testes de propriedade e mutação.

### Fase 4: Boca v0 e diálogo em texto (parcial)

- Ato de diálogo e Mente por regras, Boca v0 com Qwen2.5-0.5B-Instruct em Python, laço texto Mundo → Mente → Boca → fiscal, com `TurnRecord`. PR #43 (01/12).
- Versão do laço em Kotlin (`engine/dialogue-core`), com paridade com o Python. PR #48 (interrogatório de um caso no app `sample`, 01/12), testes de emulador na PR #53.
- Métricas automáticas são **proxies lexicais** (`training/reports/SAMPLE_phase4_*`, `SAMPLE`).
- **Teste de APK com o modelo treinado no aparelho** (04/12/2026, relatado pelo Wagner; medição de sessão única, `SYNTHETIC`, sem repetição). APK de teste com `SYNTHETIC_sft_v0_gpu_full_epoch2-f16.gguf` (GGUF f16, 988 MB) copiado para `assets/models/` e, no primeiro uso, para `filesDir/models/`. Rodou no Xiaomi 220333QL. No caso `case00003`, 5 respostas: 4 do modelo na primeira tentativa e 1 (Tito) que falhou em 3 tentativas (`ROOM_MISSING` e `TIME_MISSING`; saída "Estava em casa, senhor.") e caiu no texto de reserva. Latência de 6 a 9 s por resposta depois do aquecimento, e 21 s na primeira. O registro JSONL agora grava `diagnostics` por turno (tentativas, problemas, saídas brutas). PR #83 (documentação deste registro, aberta).
- Juiz por LLM: não construído. Revisão manual: não feita.

### Fase 5: micro-modelo destilado (em andamento, o mais avançado)

- Pipeline de geração de dados com o professor **Qwen2.5-7B-Instruct GGUF Q6_K**, aprovado pelo fundador (licença Apache-2.0, lida na fonte). Registro em `docs/third_party.md`. PRs #50 (aberta), #62, #63, #64 (aberta), #65 a #68.
- Lote `batch_001_seeds00000_20261202-171540`: 12.742 pares lidos, 10.969 aceitos e gravados, 10.431 para treino e 538 para teste, por caso. Ficha em `docs/dataset_cards/SYNTHETIC_sft_v0.md` (PR #66, #67).
- Lotes de GPU `seeds100000` e `seeds100248`: `seeds100248` tem 879 de 1.000 aceitos, ficha na PR #65. Ficha de `seeds100000` na PR #64, ainda aberta.
- **SFT v0, rodada `SYNTHETIC_sft_v0_gpu_full`** (no PC, RTX 4060 8 GB, Qwen2.5-0.5B-Instruct, 2 épocas, 1.304 passos). Perda de teste corrigida no conjunto de 538 pares: época 1 = 1,0255, época 2 = 0,9961. Aceito pelo fundador como **v0** em 03/12/2026, com limites conhecidos (respostas repetidas, algumas linhas sem sentido, "Senhor" em excesso, ato às vezes ignorado). Amostras em `models/SYNTHETIC_sft_v0_gpu_full/samples.md`.
- **SFT combinado `SYNTHETIC_sft_combined_split_v0`** (lotes 01 e 03, divisão por caso, seed 20261203; no PC). 2 épocas, 1.404 passos, CUDA, 4.851 s. Perda de validação: época 1 = 1,0006 (`run.json`) ou 1,0003 (`summary.md`); época 2 = **0,9719**, escolhida. Avaliação por amostra de 200 pares (`models/eval_SYNTHETIC_sft_combined_split_v0/summary.md`):
  - "senhor" como vocativo: 100% no treinado, 6% no base. **Problema aberto.**
  - tratamento tu/você ao detetive: 6% no treinado, 8% no base.
  - truncado, duplicados, mais de 3 frases, mais de 60 palavras: 0% no treinado. Base: 4,5%, 6,5%, 20%, 4%.
  - média de palavras: 15,7 (treinado) e 21,3 (base).
- Divisão por caso e scripts de treino (`distill_train.py`, `eval_samples.py`, `make_dataset_card.py`, `merge_batches.py`): feitos e testados sem torch (`training_prep/tests/`, 28 testes).
- `progress_status.py` e tela de treino de GPU: PR #63, #67, #68 (aberta).
- **Boca v0 gerada na amostra de 200 pares** (relatado pelo Wagner em 04/12/2026): `checks_boca_v0.jsonl` e `replies_boca_v0.jsonl` no PC (em `models/`). Ainda não conferidos pelo Claude: os números dessas saídas não foram lidos nesta sessão.
- **Avaliação do micro-modelo principal `SYNTHETIC_sft_v0_gpu_full`, época 2** (relatado pelo Wagner em 04/12/2026; não conferido pelo Claude): vocativo "senhor" em 66%, tratamento tu/você ao detetive em 7%, zero nas demais checagens, média de 13,6 palavras.
- **Comparação SYNTHETIC v0 gravada** (relatado pelo Wagner em 04/12/2026): `models/comparacao_SYNTHETIC_v0` no PC, com CSV, MD e JSON. Ainda não conferida pelo Claude: os números não foram lidos nesta sessão. Ela ainda não cobre latência, memória nem bateria no aparelho.

### Fase 6: Mente que aprende (em andamento, meta não atingida)

- Rastreador de crenças com teste de acurácia em jogos simulados, cinco estilos de detetive, política pequena e laço de RL com recompensa tripla. PRs #41 (01/12) e #45 (01/12, treino em casos gerados).
- Aprendiz no aparelho (`engine/mind-learner`, desligado por padrão, testado na JVM, não ligado ao app). PR #61 (02/12).
- Cabeças por estilo (PR #57, mesclada em 01/12, apesar do título "not merged") e busca de validação (PR #55, ADR 0013).
- **Meta não atingida:** taxa de vitória média 0,47 e espalhamento entre estilos de 0,55 (agressivo 0,25, focado em horários 0,80). Cabeças por estilo: espalhamento caiu a 0,24, mas a média caiu a 0,42 (ADR 0014).

### Fase 7: voz (em andamento)

- Mapeamento `PolicyAction` → `ProsodySpec`, pistas vocais por personagem, planejamento de segmentos para streaming, kit de teste de audição com formulário pt-BR offline. PR #42 (01/12) e #60 (02/12).
- Adaptador Piper escrito, **não executado**.

### Fase 8: orquestrador em tempo real (em andamento)

- Pipeline em fluxo com filas limitadas e cancelamento, interrupção, antecipação e perfil do aparelho, em JVM (`engine/orchestrator`). PR #52 (mesclada em 02/12). A PR #59 foi fechada sem mescla.
- Testes com dados falsos, não com modelos reais. Limiares do perfil são placeholders.

### Fase 9: o jogo (telas prontas, motor parcial)

- Nove telas em Flutter, em pt-BR, en e es, com estados de carregamento, vazio e erro, sobre um motor de roteiro (`game/lib/screens/`). PR #51 (01/12).
- Ponte Pigeon e `NativeGameEngine` com o motor Kotlin (`dialogue-core`), com Boca pelo llama.cpp se o arquivo GGUF estiver no aparelho. PR #56 (02/12).
- Build Android do jogo com AGP 9.1.1 e Gradle 9.3.1 (PR #56).

### Fase 10: segurança (só as regras)

- `docs/safety.md` tem apenas as regras da Fase 0 (sem rede em jogo, telemetria opt-in, mentira só na ficção). Nenhum teste da fase foi escrito.

### Fase 11: relatório e SDK (só o rascunho)

- Rascunho do relatório FAPESP em pt-BR (`docs/drafts/technical_report_DRAFT_pt.md`), PR #54 (01/12).
- `docs/technical_report.md` ainda diz que o texto será gerado por script na Fase 11, a partir de resultados reais. O script não existe.

### Documentos de apoio e processo

- ADRs 0001 a 0015 em `docs/decisions/` (com 0002 e 0014 repetidos; ver Divergências).
- Relatórios de treino e de avaliação em `training/reports/` e `models/` (no PC). Todos marcados `SYNTHETIC` ou `SAMPLE`.
- `docs/budget.md`, `docs/spikes.md`, `docs/world.md`, `docs/demo.md`, `docs/tts_pt_voice_plan.md`, `docs/voice_recording_plan.md`.

---

## Falta

Por fase, na ordem do CLAUDE.md. Itens marcados **[decisão]** precisam de uma decisão do fundador (Wagner) antes de seguir.

### Fase 0
- Compilação do `engine` e do `game` no PC (Android SDK, NDK, Flutter), com a função "hello" do C++ chamada do Kotlin e do Flutter.
- App `sample` rodando num aparelho físico, mostrando a mensagem do C++.
- Proteção da branch `main`: **existe uma regra ativa** (conferida pelo Wagner, 04/12/2026, com print): exige pull request antes de mesclar, com 1 aprovação obrigatória, de outra conta. Não exige checks de status (CI não é obrigatório), não exige revisão de Code Owners e não descarta aprovações antigas. Não foi alterada. **[decisão]** se o CI passa a ser obrigatório.

### Fase 1
- Três repetições de `standard_session_v1` com latência (a sessão feita não tem turnos respondidos, então não há latência).
- Confirmar a marca `SELF_REPORTED` (ADR 0003).
- Revisar o cenário de rascunho em `bench/scenarios/standard_session_v1.json`.
- Spikes de cada candidato (LLM, STT, VAD, TTS) em cada um dos três aparelhos de referência. Os aparelhos de entrada (4 GB) e topo de linha (12 GB) ainda não foram comprados (`docs/device_lab.md`).
- **Runtime do jogo escolhido: llama.cpp (GGUF)**, por decisão do Wagner (04/12/2026). ADR 0006 aceito nessa data. Faltam as medições de PSS, tempo e comparação com outro candidato antes de checar o orçamento. Os ADRs de TTS e STT seguem propostos.
- Orçamento de memória (não medido) e latência por módulo (`docs/budget.md`).
- Versões de modelo registradas no arquivo do app antes de qualquer relatório.
- **TTS decidido: Kokoro, por enquanto** (decisão do Wagner, 04/12/2026). Piper e espeak-ng são GPL-3.0 e seguem só para uso interno. Falta verificar o pt-BR do Kokoro (ver `docs/third_party.md`).
- **[decisão]** Se o engine deve começar as medições de latência agora, já que o pipeline de fala ainda falta (`docs/STATUS.md`).

### Fase 2
- Gravação do conjunto de teste (~300 perguntas) com voluntários, consentimento registrado e sotaques e ruídos variados.
- WER com pelo menos dois modelos, incluindo um genérico do mesmo tamanho.
- Latência do STT na bancada (depende do aparelho).
- Adaptação leve ao vocabulário do jogo (opcional).

### Fase 3
- **Fase 3 não muda por enquanto** (decisão do Wagner, 04/12/2026). O gerador segue como está, mesmo com 100% dos casos passando. A aprovação formal da fase segue pendente.
- Calibração de dificuldade com jogadores (os intervalos não foram calibrados).

### Fase 4
- Juiz por LLM (só em desenvolvimento), validado contra uma amostra revisada à mão. Amostra preparada em `training/reports/SAMPLE_phase4_hand_review_pending.csv`, ainda sem revisão.
- Caso completo jogado em texto no app `sample`, com `TurnRecord` no aparelho.
- Latência, memória e bateria da Boca v0 num aparelho físico. Parcial: latência de uma sessão no Xiaomi 220333QL (6 a 9 s por resposta, 21 s na primeira), sem memória nem bateria.
- Nome do modelo na tela de status é texto fixo ("Qwen2.5-0.5B-Instruct Q4_K_M", em `LlamaMouth.kt`). Deve vir do arquivo carregado, senão a tela não mostra o modelo que está rodando.
- Falhas de checagem do modelo treinado (`ROOM_MISSING`, `TIME_MISSING`, vocativo "senhor") fazem o texto de reserva aparecer. Isso é limite do modelo, não do motor, e fica para a próxima rodada de treino.
- Quantização da Boca v0 comparada com o float32 usado no PC.

### Fase 5
**Próximo passo escolhido (para o Wagner rodar à mão, com tela, no PC):** abrir `models/SYNTHETIC_sft_v0_gpu_full/samples.md`, ler 10 pares e marcar os que estiverem errados. Motivo: os números reportados do `gpu_full` ainda não foram conferidos, e a tabela não deve ser citada em relatório sem isso. Depois disso, o passo seguinte é gerar o APK do jogo para testar a Boca v0 no aparelho (pendência da Fase 4).

**Estado (atualizado em 04/12/2026, após as PRs #73 e #76):**

- **Modelo de teste: `SYNTHETIC_sft_v0_gpu_full`, época 2** (decisão do Wagner, 04/12/2026). Usado agora só para teste, não para o jogo. Os resultados foram reportados pelo Wagner e estão na tabela de comparação (PR #76, mesclada em 04/12, commit `5cd9115`): vocativo "senhor" em 66%, tu/você em 7%, zero nas demais checagens, média de 13,6 palavras. Ainda não conferidos pelo Claude.
- **Tela de comparação da Fase 5** (PR #73, mesclada em 04/12): `training/caso_training/compare/`. A coluna `gpu_full` entrou pela PR #76.
- **Comparação justa, parte feita:** Boca v0 (`checks_boca_v0.jsonl` e `replies_boca_v0.jsonl`) e a comparação `models/comparacao_SYNTHETIC_v0` gravadas, reportadas pelo Wagner e não conferidas. Falta: conferir os números, incluir um modelo geral de tamanho igual, e medir latência, memória e bateria no aparelho.
- **Falta ler amostras de respostas** do `gpu_full` antes de usar a tabela em qualquer relatório.
- Investigar o vocativo "senhor": 100% na rodada combinada, 66% no `gpu_full`. Tratamento tu/você ao detetive: 6% na combinada, 7% no `gpu_full`. Regra do prompt: "o senhor". Antes de usar o modelo no jogo, checar (ver Divergências).
- **Fechado (04/12/2026): arquivos de validação.** `train_combined_seeds0_to_100500.validation.jsonl` e `models/SYNTHETIC_sft_combined_split_v0/data/validation_chat.jsonl` têm 1.238 linhas cada, 1.238 `pair_id` únicos, os mesmos `pair_id` e na mesma ordem (sha16 `ccc75f6ae4928fc5` nos dois). Verificado à mão no PC, em leitura, sem GPU.
- **Fechado por decisão do Wagner (04/12/2026): diferença de perda de época 1** (1,0006 em `run.json` contra 1,0003 em `summary.md`). Irrelevante agora, não será conferida.
- **Problemas do `gpu_full` (leitura de 25 pares, Wagner, 04/12/2026):** frases repetidas e falas sem sentido. Eles impedem o uso no jogo.
- **Próxima versão a treinar (depois de os testes do `gpu_full` terminarem):** (a) diversificar os dados de treino, já que as fichas de personagem vêm de poucos modelos (`data_gen/sheets.py`) e as falas se repetem; (b) checar repetição no treino, com filtro de frases e linhas repetidas antes do treino e medição depois dele.
- Quantização e exportação para o runtime (GGUF não gerado, por decisão: ver Decisões).
- Ficha de modelo em `docs/model_cards/` (a pasta não existe no repositório).
- Ficha da rodada combinada (`SYNTHETIC_sft_combined_split_v0`), que ainda não tem `docs/dataset_cards/` próprio.
- PRs #50 e #64 foram fechadas sem mescla em 04/12, e a #68 foi mesclada. Se a ficha de seeds100000 ainda for necessária, reabrir como nova PR.

### Fase 6
- Atingir a taxa de vitória-alvo por estilo (meta não atingida: média 0,47, espalhamento 0,55; cabeças por estilo: espalhamento 0,24 com média 0,42).
- Ligar o aprendiz no aparelho ao app, medir memória, tempo e bateria.
- Resetar, limitar tempo e energia (ADR 0015, já na JVM; faltam os testes no aparelho).

### Fase 7
- Ouvir: aplicar o kit de teste de audição a voluntários (nenhuma nota dada).
- Gerar áudio: precisa do arquivo de voz Piper (`pt_BR-cadu-medium` do spike) e do `kit.py synthesize`. Depende da decisão de TTS da Fase 1.
- Renderizar a altura (pitch), que o Piper não controla. Falta um método.
- Ajuste fino de emoção em pt-BR (opcional, não iniciado).
- Voz própria por personagem no aparelho.

### Fase 8
- Latência ponta a ponta, memória e bateria nos três aparelhos, com detalhe por etapa.
- Conversa por voz ao vivo no app (depende de STT em streaming, que o whisper atual não faz).
- Taxa de acerto da antecipação no pipeline real (hoje ociosa, porque o whisper é em lote).
- Mente e verificador de persona no aparelho. A guarda de persona já está no engine (PR #80), mas não foi medida no aparelho.
- Filtros de saída (Fase 10 também).

### Fase 9
- Rodar casos completos do início à revelação num aparelho físico, por voz e por texto.
- Microfone e fala no interrogatório. Confrontação e pistas já estão no `dialogue-core` (PR #81), e falta ligá-las ao jogo e testar no aparelho.
- Download dos modelos na primeira execução, com aviso do tamanho.
- Casos gerados pelo Mundo no jogo. A partida ainda usa o documento de amostra `case_seed3`, agora marcado como SYNTHETIC (PR #78).
- Passe de leitor de tela e de desempenho (`docs/demo.md`). Os testes de widget de briefing, interrogatório e acusação já estão na PR #79.
- Tela 8 (perfil do detetive) e tela 9 (configurações: telemetria opt-in, apagar dados de aprendizado).
- PR #58 foi mesclada em 04/12. A inversão de base e head na abertura foi registrada antes; não conferi se ela foi corrigida.

### Fase 10
- Testes automatizados de tentativas de tirar o personagem do papel e de conteúdo impróprio, com relatório.
- Filtro de saída dentro do personagem.
- Teste de "sem rede em jogo" no aparelho em modo avião.
- Tela de consentimento da telemetria e apagamento de dados de aprendizado.
- `docs/safety.md` completo (hoje tem só as regras da Fase 0).

### Fase 11
- Build de teste fechado na Play Store, com telemetria opt-in.
- Roteiro e formulário com jogadores.
- SDK `.aar` com documentação, app de exemplo e guia "crie seu personagem em 30 minutos".
- Script que gera `docs/technical_report.md` a partir de resultados reais.

### Pendências gerais (sem fase)
- **[decisão]** Aprovação do fundador para cada fase concluída (regra 11). Hoje só a Fase 0 (03/12) e a Fase 3 (pendente) têm registro.
- Atualizar `docs/STATUS.md` do repositório, que está defasado em relação ao do PC (o do PC registra a aprovação da Fase 0 e a aceitação do SFT v0).
- Registrar a PR #69 (PROGRESSO antigo): diz que `engine/` e `game/` não existem neste repositório. Isso não é mais verdade.
- **Próxima etapa (decisão do Wagner, 04/12/2026): perguntas livres ao suspeito.** Treinar um modelo mais avançado que responda a perguntas abertas, ligado aos fatos do caso, de forma coerente com as regras do jogo. Depois, gerar partidas novas. Depende de dois itens: o gerador no celular (em andamento) e a melhora do Boca nas falhas de sala, de horário e do vocativo "senhor" (ver Fase 4). Nada disso começou ainda.

---

## Divergências com o CLAUDE.md

Cada item diz o que o CLAUDE.md pede, o que foi feito e o que decidir. Nenhuma divergência é corrigida aqui sem o fundador. Quando o fundador já decidiu, a decisão está registrada.

1. **Uma fase por vez (regra 11).** O CLAUDE.md pede que se pare ao fim de cada fase para aprovação. Fases 1 a 9 avançaram em paralelo, com PRs abertas ao mesmo tempo, e a Fase 9 (jogo) saiu antes da Fase 4 (Android) e da Fase 8. **Decidir:** aceitar o paralelismo e registrar, ou reordenar.
2. **Uma branch por fase (CLAUDE.md, seção 11 e "Configuração do GitHub").** O CLAUDE.md pede `phase-0-foundation`, `phase-1-bench` etc. Os PRs das fases 2 a 9 usam branches `claude/project-thread-*`. **Decidir:** atualizar o CLAUDE.md ou renomear as próximas.
3. **PR #58 (mesclada em 04/12) foi aberta com base e head invertidos.** Base `claude/project-thread-jex82b`, head `main`. Isso mistura o `main` na branch de trabalho em vez de levar a branch para o `main`. Está aberta, com CI pendente. **Decidir:** refazer a PR com a direção certa, ou fechar.
4. **Proteção da `main` (existe, com lacunas).** O CLAUDE.md pede `main` protegida, com nada entrando sem PR e CI verde. A regra ativa exige PR e 1 aprovação de outra conta, mas o CI não é obrigatório, não há revisão de Code Owners e aprovações antigas não são descartadas. A PR #70 foi mesclada, e o CI só aparece como verificação, não como bloqueio. O texto antigo de `docs/STATUS.md` ("não configurada") está defasado. Não mudar a regra sem decisão do Wagner (regra 10).
5. **Três repetições por cenário (CLAUDE.md, seção 9).** O fundador decidiu, em 01/12 (PRs #16 e #17), que uma sessão válida basta para a fase de espera. O CLAUDE.md ainda pede três. **Decidir:** atualizar a seção 9 com a decisão.
6. **Registro de experimentos (regra 8 e `docs/experiments.md` na seção 7).** `docs/experiments.md` diz "No entries yet" e nenhuma rodada de treino foi registrada nele. As rodadas SFT v0 e combinada estão só em arquivos do PC e em `docs/dataset_cards/`. O CLAUDE.md pede MLflow ou equivalente.
7. **Dados e modelos versionados com DVC (regra 8 e Fase 0).** O `.gitignore` menciona DVC, mas o repositório não tem `.dvc`, e os dados ficam em pastas do PC e em arquivos do projeto. **Decidir:** montar o DVC ou aceitar outro mecanismo e registrar.
8. **Marcas `SYNTHETIC` no nome dos arquivos (regra 1).** Arquivos de dados como `batch_001_seeds00000_*.jsonl`, `train_combined_seeds0_to_100500*`, `train_filtered_seeds00000*` e `lotes_gpu/*` não têm a marca no nome. As pastas de modelo têm (`SYNTHETIC_sft_*`). **Decidir:** renomear ou criar um registro com a marca. Renomear arquivo de dados exige aprovação (regra 10).
9. **Registro inválido de perda no PC (regra 1).** `models/SYNTHETIC_sft_v0_gpu_full/run.json` tem perda de teste de 3,5476 e 3,7750, inválida (o avaliador pontuava a última mensagem do usuário). O `docs/STATUS.md` do repositório marca isso como não usado, mas o arquivo continua no PC. Confirmar o registro correto antes de citar.
10. **Vocativo e tratamento tu/você no micro-modelo (regra do prompt e seção 2.4 "naturalidade").** O CLAUDE.md pede coerência de persona. A rodada combinada tem "senhor" em 100% das respostas do treinado. A Fase 5 precisa tratar isso antes de qualquer integração, e `PROGRESSO` (decisões) proíbe usar o modelo no jogo sem resolver ou aceitar explicitamente.
11. **Módulos do engine (seção 7).** O CLAUDE.md lista `engine/ear/ world/ mind/ mouth/ voice/ orchestrator/ telemetry/ core/ native/ sample/`. O repositório tem `core/`, `sample/`, `orchestrator/`, `imaginarium/`, `benchcore/`, `dialogue-core/`, `mind-learner/`, `pipeline-*-native/` e `spike-*/`. Não há `ear/`, `mouth/`, `voice/` nem `telemetry/`. O Mundo está em Python (`training/caso_training/world/`), não no engine. **Decidir:** atualizar a seção 7 do CLAUDE.md para o que existe, ou mover o código.
12. **Modelos e dados ficam no PC, fora do DVC (seção 7, `models/` e `data/`).** Mesmo ponto do item 7.
13. **Ficha de modelo (seção 8, Fase 5).** `docs/model_cards/` não existe. Nenhum modelo tem ficha própria.
14. **Ficha de dados de cada base (seção 8, Fase 5).** A rodada combinada não tem `docs/dataset_cards/` próprio. Existem fichas para os lotes `seeds00000`, `seeds100248` e `sft_v0`. A de `seeds100000` está na PR #64, aberta.
15. **Pronto quando da Fase 0.** O CLAUDE.md pede que o app `sample` rode num aparelho e mostre a mensagem do C++. A Fase 0 foi marcada como aprovada no PC, sem essa evidência. **Decidir:** registrar a aprovação como exceção, ou manter a Fase 0 aberta até o teste no aparelho.
16. **Piper (GPL) contra a regra 4 e a seção 4.2.** A seção 4.2 cita Piper como candidato, e a regra 4 pede licença clara antes do uso, senão parar e avisar. O fundador decidiu uso interno só (PR #24, 01/12), e o app não pode usar Piper nem espeak-ng sem mudar a licença do jogo. **Decidir:** escolher o runtime de TTS para o app (ver Falta, Fase 1).
17. **Teste de verificador com 100% de aprovação (Fase 3).** O CLAUDE.md pede "pelo menos 95%", e 95% foi atingido. Mas o próprio `docs/STATUS.md` diz que o resultado é "por construção". **Decidir:** se o gerador precisa ficar mais difícil antes da Fase 4 (ver Falta, Fase 3).
18. **Aprovação do professor (regra 3).** O professor Q6_K foi aprovado pelo fundador (`docs/dataset_cards/SYNTHETIC_sft_v0.md`), mas `docs/third_party.md` registra a decisão de 02/12, e a ficha diz "aprovado em 03/12". **Confirmar** qual data vale e registrar uma só.
19. **Duplicatas de ADR.** Há dois `0002-*` e dois `0014-*` em `docs/decisions/`. A numeração da seção 7 não prevê duplicatas. **Decidir:** renumerar.
20. **Relatório técnico (seção 8, Fase 11).** O CLAUDE.md pede que ele seja gerado por script a partir de resultados reais, e que não seja escrito à mão. `docs/technical_report.md` diz isso, e o rascunho em `docs/drafts/` foi escrito à mão (PR #54, mesclada). **Decidir:** tratar o rascunho como rascunho explícito e não citá-lo como resultado.
21. **PRs com título de "não mesclar" foram mescladas (regra 11).** #32, #33, #34, #35 e #57 têm títulos como "no merge" ou "not merged", mas o GitHub registra mescla em 01/12. Seu conteúdo está no `main`, e os textos de STATUS que dizem "não mesclado" estão defasados. **Decidir:** registrar a mescla como aceita, ou reverter; e tratar o título como fonte de verdade ou não.

---

## PRs

### Abertas

PR #83 (documentação do teste de APK, 04/12/2026). Nenhuma outra PR aberta em 04/12/2026, às 12:05 UTC (depois da limpeza feita pelo Wagner).

### Mescladas, por fase

- **Fase 0 e 1:** #1 a #14, #25 a #38 (spikes e medições), incluindo #32 a #35, que têm título de "não mesclar".
- **Fase 2:** #44, #46, #49.
- **Fase 3:** #40 (01/12).
- **Fase 4:** #43, #48, #53.
- **Fase 5:** #62 (registro do SFT v0), #63 (importação da bancada e tela de lote GPU), #65, #66, #67.
- **Fase 6:** #41, #45, #55, #57 (título "not merged", mas mesclada), #61.
- **Fase 7:** #42, #60.
- **Fase 8:** #52, #59 (fechada, sem mescla).
- **Fase 9:** #51, #56, #58 (mesclada em 04/12), #78 (caso gerado marcado como SYNTHETIC), #79 (testes de widget de briefing, interrogatório e acusação).
- **Fase 8:** #80 (guarda de persona no engine, substitui o placeholder), #81 (fluxo de confrontação e pistas no `dialogue-core`).
- **Fase 5 e processo, 04/12:** #68 (progresso do treino), #71 (reverte a medição da sessão 1), #72 (decisões de 04/12 e progresso da Fase 5), #73 (tela de comparação), #74 (botão de início da Boca v0), #75 (tela de avaliação do gpu_full), #76 (coluna gpu_full), #77 (proposta de testes curtos no CLAUDE.md, 10 minutos).
- **Processo:** #15, #16, #17 (regras de medição, ver Divergências, item 5), #69 (este arquivo, versão anterior).

### Fechadas sem mescla

- #50 (Fase 5, pipeline de dados, fechada em 04/12, sem mescla; o código de treino já está em `main` por outras PRs).
- #59 (lógica de referência do orquestrador). Fechada em 02/12, sem mescla. O código real do orquestrador está na #52.
- #64 (ficha de lote GPU seeds 100000), fechada em 04/12, sem mescla. Ficha ainda não está em `main`.

### Mescladas com título de "não mesclar"

- #32, #33, #34, #35 (spikes Piper, ADRs de runtime, medição e sessão 1) e #57 (cabeças por estilo). Os títulos dizem "no merge" ou "not merged", mas o GitHub registra mescla em 01/12. Ver Divergências, item 21.

---

## Decisões

- **Runtime do jogo: llama.cpp (GGUF), decidido pelo Wagner em 04/12/2026.** ADR 0006 aceito. As medições do ADR ainda faltam.
- **Diferença de perda de época 1 não será conferida** (decisão do Wagner, 04/12/2026): é irrelevante no momento.
- **GGUF gerado para teste no aparelho** (decisão do Wagner, 04/12/2026): `SYNTHETIC_sft_v0_gpu_full_epoch2-f16.gguf`, f16, 988 MB, convertido do checkpoint em safetensors. A versão quantizada Q4_K_M ainda não foi gerada. Esta decisão vale só para teste no aparelho; não substitui a fase de medição.
- **Próxima etapa: perguntas livres ao suspeito, ligadas aos fatos do caso** (decisão do Wagner, 04/12/2026). Só começa depois do gerador no celular e da melhora do Boca. Ver "Pendências gerais".
- **Texto de reserva mantido como está** (decisão do Wagner, 04/12/2026). Ele é usado quando as 3 tentativas do modelo falham nas checagens. Será revisto depois que o app estiver pronto, junto com a melhoria do modelo.
- **O modelo não vai para o jogo sem resolver o vocativo "senhor" e o tratamento tu/você**, ou sem uma decisão explícita de aceitar esses casos.
- **Dados e modelos ficam fora do Git** (conforme `CLAUDE.md`). Este arquivo registra caminhos e hashes, não os arquivos.
- **`SYNTHETIC_sft_v0_gpu_full`, época 2, é modelo de teste, não modelo para o jogo** (decisão do Wagner, 04/12/2026). Ele tem problemas de repetição de frases e de fala sem sentido, vistos na leitura de 25 pares feita pelo Wagner. A próxima versão será treinada depois, com dados mais variados e com checagem de repetição no treino. O vocativo "senhor" cai para 66% nessa rodada, contra 100% da rodada combinada, e o tratamento tu/você fica em 7%. O resultado é reportado pelo Wagner e ainda não foi conferido pelo Claude. A rodada combinada fica como referência, com o problema do vocativo registrado.
- **Fase 5 segue mesmo com o vocativo "senhor" (decisão do Wagner, 04/12/2026).** O vocativo aparece em 100% das respostas do treinado (200 pares, `SYNTHETIC_sft_combined_split_v0`). Wagner decidiu prosseguir com a Fase 5 assim mesmo. O problema continua registrado em "Em aberto" e precisa ser tratado antes de o modelo entrar no jogo.
- **Teacher Q6_K aprovado pelo fundador.** Licença Apache-2.0 lida na fonte (`docs/third_party.md`). O OLMo 2 7B Instruct saiu da lista porque o treino dele usa saídas de Gemma (`docs/third_party.md`, 01/12).
- **Piper e espeak-ng só para uso interno** (decisão do fundador, PR #24, 01/12).
- **Caminho sem USB** para a bancada (ADR 0003): o app grava arquivo, e o PC importa.
- **Fase 0 aprovada em 03/12/2026** (segundo `docs/STATUS.md` do PC). Ver Divergências, item 15.
- **SFT v0 (`SYNTHETIC_sft_v0_gpu_full`) aceito como primeira versão** pelo fundador, em 03/12/2026, com os limites da ficha.

---

## Como manter este arquivo

- Atualize este arquivo na mesma PR que muda o estado de uma fase. Não deixe para depois.
- Ao concluir um item de "Falta", mova-o para "Feito" com a data e o número da PR.
- Ao encontrar divergência nova com o CLAUDE.md, acrescente um item em "Divergências com o CLAUDE.md". Não corrija o CLAUDE.md sem o fundador.
- Resultado de aparelho físico só entra com a marca de medição real. Dados de emulador, de professor ou de amostra levam `EMULATOR`, `SYNTHETIC` ou `SAMPLE` no nome.
