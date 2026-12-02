# Caso Aberto: relatório técnico

> **RASCUNHO DE TRABALHO. NÃO É O RELATÓRIO OFICIAL.**
> `docs/technical_report.md` continua como está, porque o próprio arquivo diz que só um script gera esse texto a partir de resultados reais (CLAUDE.md, regra 1 e fase 11). Este rascunho fica em `docs/drafts/` até o fundador decidir o destino.
>
> Regras deste rascunho:
> - Todo número vem de um arquivo do repositório, citado ao lado. Nada foi estimado.
> - `SAMPLE`, `SYNTHETIC` e `EMULATOR` aparecem onde se aplicam.
> - Medições de um único aparelho em uma única sessão aparecem como **SESSÃO ÚNICA**. Não são resultado final (CLAUDE.md, seção 9).
> - Onde falta dado, há um `TODO`.

**Estado em 2026-12-01.** O projeto está na fase 1 (bancada de medição e escolha de runtimes) e em partes das fases 2, 3, 4, 6, 7 e 9. Nenhuma medição de memória foi feita no motor inteiro. Nenhuma medição de latência foi feita com o protocolo completo de 3 repetições. Não há avaliação de voz por ouvintes.

---

## 1. Resumo

O Caso Aberto é um motor de personagens de voz com IA que roda inteiramente no aparelho, sem internet, em Android de 4 a 8 GB de RAM. O primeiro produto de demonstração é um jogo de detetive por voz e texto.

Até agora, o repositório mostra o seguinte:

- Um gerador simbólico de casos, com verificador de solucionabilidade. Em 10.000 casos sintéticos, todos passaram no verificador. A taxa de 100% vem da construção do gerador, não de uma propriedade medida do jogo (seção 7.3).
- Um ciclo de diálogo em texto (Mundo, Mente, Boca, fiscal) com dois backends de Boca. O de controle usa respostas fixas por modelo. O que usa o modelo de 0,5 bilhão de parâmetros (Qwen2.5-0.5B-Instruct) apresentou contradições factuais na primeira linha de 42% dos turnos, em uma amostra pequena.
- Uma política de simulação que aprende com detetives simulados. Em 270 casos gerados, a média de vitória do detetive foi 0,47 para a política aprendida, contra 0,19 da política fixa. A dispersão entre estilos de detetive foi 0,55, então a meta de taxa próxima de 0,5 em todos os estilos não foi atingida.
- Medições de uma única sessão em um único aparelho (Xiaomi 220333QL) para síntese de voz, reconhecimento de fala e modelo de linguagem. O reconhecimento de fala ficou muito acima da meta de latência.

O resultado mais forte é a viabilidade de geração e verificação de casos. O resultado mais fraco é a latência de reconhecimento de fala, que está longe da meta. A pergunta de memória no aparelho de 4 GB continua sem resposta.

---

## 2. Pergunta de pesquisa

> É possível ter um personagem de IA que ouve, pensa, aprende com o jogador e responde com voz natural e emocional em português, **offline e em tempo real**, num Android de 4 a 8 GB de RAM?

Fonte: CLAUDE.md, seção 2.1.

---

## 3. Metas medidas e status

As metas são hipóteses que podem falhar (CLAUDE.md, seção 2.4). A tabela mostra o estado atual de cada uma.

| Meta | Alvo (8 GB / 4 GB) | Estado atual | Fonte |
| --- | --- | --- | --- |
| Latência percebida, fim da fala até a voz | < 1,0 s / < 1,5 s | Não medida no motor inteiro. Os estágios somados no plano dão 1,00 s e 1,50 s, mas são estimativas. | `docs/budget.md` |
| Pico de memória do motor inteiro | < 3 GB / < 1,5 GB | **Não medido.** Só há PSS por app, em sessão única. | `docs/budget.md`, medição de 2026-12-01 |
| Bateria em 30 min de jogo | < 6% / < 8% | **Não medida.** A bateria ficou em 74% a 75% durante os testes, com resolução de 1%. | medição de 2026-12-01 |
| WER do reconhecimento no conjunto de teste | abaixo do modelo genérico de mesmo tamanho | **Não medido.** Não há gravações reais ainda. | `docs/decisions/0012-stt-test-set-and-wer.md`, `training/stt_eval/README.md` |
| Naturalidade da voz (nota 1 a 5) | ≥ 3,5 / ≥ 3,0 | **Não medida.** Nenhum ouvinte avaliou. | `training/caso_training/listening.py`, `docs/STATUS.md` |
| Contradições factuais por partida | 0 | Modo de controle: 0,00. Modo Qwen 0,5B: 0,42 na primeira linha, 0,00 na linha final, em amostra de 40 turnos. | `training/reports/SAMPLE_phase4_*_report.md` |
| Micro-modelo vs. modelo geral de mesmo tamanho | melhor fidelidade ao ato e à persona | **Não iniciado.** A fase 5 não tem código no repositório. | `training/distill/`, `training/data_gen/` vazios |
| Adaptação da Mente | taxa-alvo em poucas partidas, melhor que política fixa | Parcial. Ver seção 7.6. | `training/reports/SYNTHETIC_SAMPLE_phase6gen_test_report.md` |
| Casos gerados que passam no verificador | ≥ 95% | 100% (10.000 de 10.000) | `training/reports/SYNTHETIC_world_batch_10000_FULL_RUN.md` |

---

## 4. As cinco inovações e o estado de cada uma

1. **Decomposição neuro-simbólica e micro-modelo destilado.** A parte simbólica (Mundo e Mente) decide o que o personagem diz. Um modelo de linguagem pequeno decide como dizer. Estado: a parte simbólica existe (fases 3, 4 e 6). A destilação (fase 5) **não foi iniciada**. A Boca atual usa um modelo de 0,5 bilhão de parâmetros, não o micro-modelo destilado.
2. **Conversa em fluxo com resposta antecipada.** Estado: **não implementada no motor**. A medição da síntese de voz mostrou que o primeiro trecho de áudio pode começar cedo para textos de duas frases (464 ms, mediana de 3 execuções). O reconhecimento de fala em streaming não foi testado. `TODO: fase 8`.
3. **Aprendizado contínuo no aparelho.** Estado: a política aprendida existe e roda em Python, com exportação em JSON (1.965 parâmetros). O aprendizado **no aparelho** não foi feito. A conclusão de que o aprendizado melhora a adaptação é parcial (seção 7.6).
4. **Voz emocional leve em português.** Estado: o mapeamento de ação da política para parâmetros de prosódia existe e é testado (`training/caso_training/prosody.py`). O adaptador do Piper foi escrito mas **não rodou** com um modelo de voz. Nenhum áudio foi avaliado. A altura (pitch) não é renderizada, porque o Piper não tem controle de altura.
5. **Escalonamento por aparelho.** Estado: **não implementado**. O plano de orçamento existe em `docs/budget.md`.

---

## 5. Arquitetura

O motor tem seis módulos (CLAUDE.md, seção 5):

| Módulo | Função | Estado |
| --- | --- | --- |
| Ouvido (`ear`) | VAD, reconhecimento de fala | Spike de VAD existe (branch `vad-spike-live`), sem medição neste rascunho. Reconhecimento medido em sessão única. |
| Mundo (`world`) | Gerador e verificador de casos, fatos, solucionador | Feito e testado (`training/caso_training/world/`) |
| Mente (`mind`) | Política, rastreador de crenças, simulação | Feito e testado em Python (`training/caso_training/mind/`) |
| Boca (`mouth`) | Geração da fala em texto | Versão de controle e versão Qwen 0,5B em Python. Versão Kotlin no `engine/dialogue-core`. |
| Voz (`voice`) | Síntese | Spike com Piper no Android, uso interno apenas (ver seção 9) |
| Orquestrador | Fluxo em tempo real | **Não iniciado** (fase 8) |

O contrato de dados é o `CaseSpec`, o `DialogAct` e o `RemainingSpec` (`schemas/`). O motor não depende do jogo (ADR 0002). A interface do jogo (fase 9) foi feita sobre um motor simulado.

---

## 6. Método e marcações

- **Medição de desempenho só vale em aparelho físico** (CLAUDE.md, regra 1). Resultados de container ou emulador levam a marca `EMULATOR` ou são descritos como medição de CPU do host.
- **Dados sintéticos** levam a marca `SYNTHETIC`. As partidas de detetive são simuladas, não jogadas por pessoas.
- **Amostras pequenas** levam a marca `SAMPLE`.
- **Uma sessão em um aparelho** é descrita como `SESSÃO ÚNICA`. O protocolo pede pelo menos uma sessão válida por cenário, com 3 repetições quando houver (CLAUDE.md, seção 9). Com uma só repetição, reporta-se o valor único.
- `TODO`: segundo `docs/STATUS.md` e a ADR 0004, o modelo do aparelho e as versões dos modelos ainda não são registrados nas execuções de spike. Isso precisa ser corrigido antes de qualquer número ser citado.

---

## 7. Resultados por fase

### 7.1 Fase 1: bancada e escolha de runtimes (SESSÃO ÚNICA, um aparelho)

Aparelho: Xiaomi 220333QL, Android 13 (API 33), arm64-v8a. Fonte: `docs/measurements/2026-12-01-xiaomi-220333ql-session1.md`.

**Síntese de voz (Piper, voz `pt_BR-cadu-medium`):**

| Teste | Resultado |
| --- | --- |
| Uma frase (3,19 s de áudio) | 842 ms até o primeiro trecho, que era o único; PSS de pico 216 MB |
| "Medir 3x", duas frases, 3 execuções | 1.º trecho: 508, 452 e 464 ms (mediana 464 ms). Total: 1477, 1411 e 1435 ms (mediana 1435 ms). PSS de pico: 197 a 207 MB |

**Reconhecimento de fala (whisper-base):**

| Teste | Resultado |
| --- | --- |
| Clipe de 4,2 s | Transcrição correta. Transcrição de 8141 ms. Carga do modelo 638 ms. PSS não medido. |

Outros registros da mesma sessão dão 8153 ms, 8138 ms e 613 ms de carga (`docs/decisions/0005`). `TODO`: consolidar os valores de carga em um só registro.

**Modelo de linguagem (Qwen2.5-0.5B-Instruct Q4_K_M, llama.cpp):**

| Teste | Resultado |
| --- | --- |
| Uma pergunta, a frio | Carga 4244 ms. Geração 1179 ms. PSS de pico 500 MB. Resposta correta. |
| "Medir 3x", mesma pergunta | Geração 1075, 3091 e 2481 ms (mediana 2481 ms). PSS de pico 483 a 587 MB. |

**Leitura honesta:**

- A geração variou de cerca de 1,1 s a 3,1 s para a mesma pergunta no mesmo aparelho. Por isso não há conclusão de latência a partir de uma sessão.
- O PSS é de cada app separadamente. O app do modelo de linguagem usou 587 MB e o app da voz, 216 MB. Nada disso mede o motor inteiro. Os orçamentos de 3,0 GB e 1,5 GB continuam sem verificação.
- O reconhecimento de fala não teve PSS medido.
- `TODO`: três repetições com o protocolo de bancada em cada candidato, e o modelo do aparelho registrado no arquivo de medição.

#### 7.1.1 Ajuste do reconhecimento de fala, sessão 2 (SESSÃO ÚNICA, celular do fundador)

Fonte: `docs/measurements/2026-12-01-stt-whisper-tuning-session2.md` (PR #49, ainda aberto). Clipe `ref_pt_01.wav`, 4,2 s. Três execuções por configuração. O modelo do aparelho não está registrado na captura de tela, e a configuração greedy com quantização q5_1 não foi registrada.

| Configuração | Mediana da transcrição | Transcrição igual à referência |
| --- | --- | --- |
| f16 base, beam 5, 4 threads (atual) | 8345 ms | sim (referência) |
| f16 base, greedy, 4 threads | 6679 ms | não ("Lavanda Loça", "ouviu") |
| f16 base, greedy, 2 threads | 12548 ms | não |
| q5_1 base, beam 5, 4 threads | **6268 ms** | sim |

Leitura: a versão quantizada com beam 5 é a melhor configuração testada. Ela acerta a transcrição e é cerca de 25% mais rápida que a atual, com 60 MB em vez de 148 MB. Mesmo assim, o passo de transcrição sozinho leva cerca de 6,3 s para 4,2 s de fala, muito acima da meta de 0,20 s a 0,30 s após o fim da fala. Ajustar o decodificador não atinge essa meta.

Limites: um clipe, um aparelho, sem WER em conjunto de teste, sem medição de memória ou bateria, sem fala ao vivo. `TODO`: confirmar o modelo do aparelho e medir a configuração greedy com q5_1.

### 7.2 Fase 2: reconhecimento de fala, script e ferramentas de WER

- Script determinístico de 300 perguntas em português, com nomes e lugares do gerador (`tools/recorder/prompts/perguntas_pt_br_v1.json`). Testado.
- Gravador com consentimento versionado e com hash, sem nome do voluntário (`tools/recorder/`). Testado com arquivos WAV gerados. A captura ao vivo não foi executada.
- Avaliador de WER por comando, com intervalos de confiança por bootstrap (`training/caso_training/stt/`). Testado com um motor falso.
- **WER em gravações reais: não medido.** Não há gravações ainda.

Único dado de precisão existente: o clipe de referência foi transcrito corretamente (WER 0,000 em um clipe). Isso não é evidência de precisão em uso (ADR 0005).

### 7.3 Fase 3: Mundo (SYNTHETIC)

Fonte: `training/reports/SYNTHETIC_world_batch_10000_FULL_RUN.md`, `docs/world.md`.

| Item | Valor |
| --- | --- |
| Casos gerados e verificados | 10.000 (sementes 0 a 9.999) |
| Passaram no verificador | 10.000 (100,00%) |
| Distribuição por tipo | furto 3.413; sabotagem 3.234; desaparecimento 3.353 |
| Tempo de execução | 11,6 s em Python 3.13.18 |

**Ressalva importante:** a taxa de 100% vem da construção do gerador, que só produz casos com as propriedades que o verificador exige. O verificador foi testado por mutações (45 testes). A taxa mostra que o gerador é consistente, não que os casos são difíceis ou divertidos. A dificuldade não foi calibrada com jogadores. O arquivo foi renomeado com o prefixo `SYNTHETIC_`, e as referências foram atualizadas (regra 1 do CLAUDE.md).

### 7.4 Fase 4: Boca v0 e ciclo de texto (SAMPLE, CPU do host)

Fontes: `training/reports/SAMPLE_phase4_control_report.md`, `training/reports/SAMPLE_phase4_qwen_report.md`. Amostra: 10 casos, 40 turnos por modo, sem juiz por LLM e sem revisão manual.

| Métrica | Controle (modelo fixo) | Qwen2.5-0,5B-Instruct |
| --- | --- | --- |
| Fidelidade ao ato (léxica) | 1,00 | 1,00 |
| Persona sem termo de metalinguagem | 1,00 | 1,00 |
| Contradição factual, primeira linha bruta | 0,00 | **0,42** |
| Contradição factual, linha final | 0,00 | 0,00 |
| Recuo para o modelo fixo (fallback) | 0,00 | 0,42 |
| Tentativas por turno (média) | 0,00 | 1,85 |
| Tempo do turno, mediana / p90 (ms, CPU do host) | 0 / 0 | 1874 / 2999 |

Leitura: o modelo de 0,5 bilhão de parâmetros errou fatos em 42% das primeiras linhas geradas nesta amostra. O recuo para o modelo fixo corrige a linha final, mas esse recuo ocorre nos mesmos 42% dos turnos. Os tempos foram medidos em CPU do host, em fp32, sem quantização. **Não são tempos de aparelho.** A amostra é pequena demais para tirar conclusões gerais sobre o modelo.

Pendências: juiz por LLM (ainda não construído), revisão manual da amostra (`SAMPLE_phase4_hand_review_pending.csv`, não revisada), e medição no aparelho (`docs/STATUS.md`). A versão Kotlin do diálogo tem 8 testes de paridade com o Python, mas o app Android não foi compilado nem executado no aparelho.

`TODO`: medir os erros factuais por categoria, não só a contradição, para dizer quais fatos o modelo erra.

### 7.5 Fase 6: Mente e detetives simulados (SYNTHETIC, SAMPLE)

Fonte principal: `training/reports/SYNTHETIC_SAMPLE_phase6gen_test_report.md` e ADR 0011.

Setup: casos do gerador da fase 3, separados por sementes em treino, validação e teste. 270 casos de teste, cada estilo de detetive joga cada caso uma vez por política. Meta de taxa de vitória: 0,5. Os detetives são simulados, não são jogadores reais.

**Taxa média de vitória do detetive, por política (teste, 270 casos):**

| Política | Média | Dispersão entre estilos (máx. - mín.) |
| --- | --- | --- |
| Omitir sempre (fixa) | 0,188 | 0,430 |
| Por regras | 0,175 | 0,430 |
| Aleatória uniforme | 0,337 | 0,270 |
| **Aprendida** | **0,473** | **0,548** |
| Aprendida sem memória | 0,472 | 0,548 |

Por estilo, a política aprendida chegou a 0,500 (metódico), 0,248 (agressivo), 0,385 (aleatório), 0,796 (focado em horários) e 0,437 (focado em motivos). Erros-padrão em torno de ±0,03.

**Duas leituras:**

- A política aprendida supera a fixa e a de regras na média. Não supera a aleatória uniforme em todas as condições. Na primeira rodada, em um caso único de teste ("stub"), a política aprendida teve média 0,477 e a aleatória uniforme teve 0,889. Esse caso de teste único ("stub") foi removido e substituído por casos do gerador (ADR 0011).
- A meta de taxa perto de 0,5 em todos os estilos **não foi atingida**. A dispersão de 0,55 mostra que a política favorece alguns estilos e prejudica outros. Uma varredura de hiperparâmetros na validação reduziu a dispersão para 0,34 com calibração por estilo, mas esse resultado não se manteve no teste.

**Outros resultados:**

- O rastreador de crenças acertou o principal suspeito em 14% a 80% dos jogos, conforme o estilo do detetive. A precisão dos fatos conhecidos ficou entre 0,89 e 0,99, com recall de 1,00.
- Nenhum caso ficou impossível de resolver e nenhum jogo terminou cedo demais para a política aprendida.
- A memória entre partidas não fez diferença mensurável (0,473 contra 0,472).

Reprodução: `cd training && python -m caso_training.mind.evaluate --split test` (cerca de 20 s na CPU do container).

### 7.6 Adaptação ao estilo do jogador

Ainda é uma hipótese. Na política aprendida, três dos cinco estilos chegaram ao alvo de adaptação, em 25 a 50 partidas (metódico, aleatório e focado em motivos). Agressivo e focado em horários não chegaram. Exemplo: "focado em motivos" foi de 0,24 para 0,52 em janelas de jogos. Esses números são de simulação, em 270 casos.

### 7.7 Fase 7: voz (sem avaliação de ouvintes)

Fonte: `docs/STATUS.md`, ADR 0010.

- Mapeamento de ação da política para parâmetros de prosódia, determinístico, com limites (`training/caso_training/prosody.py`). Testado.
- Traços vocais por personagem, em configuração validada por schema (`training/configs/voice_phase7.json`). Testado.
- Kit de escuta: lista cega, formulário offline em português, análise com chave privada. Testado. Formulário verificado em Chromium sem rede.
- **Nenhuma nota de ouvinte.** Nenhum áudio foi gerado com o modelo da voz ainda.
- **Não renderizado:** altura (pitch). O Piper não tem controle de altura.

### 7.8 Fase 9: interface do jogo (sobre motor simulado)

- Nove telas, textos em português, inglês e espanhol, e estados de carregamento, vazio e erro (`game/lib/screens/`, `game/lib/l10n/`).
- 31 testes do jogo, passando no container (`docs/STATUS.md`).
- **Não executada em aparelho.** Não há revisão com leitor de tela nem medição de desempenho (`docs/demo.md`).
- Conexão com o motor real: pendente, depende das fases 1 a 8.

### 7.9 Fases 5, 8, 10 e 11

Não iniciadas no repositório. A fase 5 (micro-modelo destilado) e a fase 8 (orquestrador em tempo real) são o caminho crítico para as inovações 1 e 2. `TODO`: data e escopo de cada uma.

---

## 8. Resultados negativos e riscos abertos

Esta seção reúne o que não funcionou ou não foi resolvido. A banca deve ler esta seção com atenção.

1. **Reconhecimento de fala longe da meta.** O whisper-base levou cerca de 8,1 s para um clipe de 4,2 s, com fator de tempo real de cerca de 1,9. Na sessão 2, a versão quantizada levou 6,3 s no celular do fundador, ainda muito acima da meta. A meta é 0,20 s (8 GB) ou 0,30 s (4 GB) após o fim da fala. O candidato medido não atinge a meta (ADR 0005). Próximos candidatos: sherpa-onnx em streaming e um modelo menor, com a perda de precisão medida em um conjunto de clipes.
2. **Modelo de 0,5 bilhão de parâmetros com erros factuais.** Contradição na primeira linha em 42% dos turnos da amostra. O recuo para o modelo fixo cobre esses casos, mas o recuo não é uma solução.
3. **Dispersão da política entre estilos.** A dispersão de 0,55 é o principal resultado negativo da fase 6. A meta não foi atingida, e a configuração que reduziu a dispersão na validação não se manteve no teste.
4. **Política aprendida pior que a aleatória uniforme no caso único de teste ("stub").** Esse resultado existiu na primeira rodada e não foi escondido (`training/reports/SYNTHETIC_SAMPLE_phase6_report.md`).
5. **Memória do motor inteiro não medida.** O orçamento de 1,5 GB no aparelho de 4 GB continua sem verificação. Esse é o risco mais importante da fase 1 para o aparelho de entrada. Se falhar, o relatório propõe uma meta maior para o nível de 4 GB ou um modo só texto (`docs/budget.md`).
6. **Taxa de 100% no gerador é por construção.** A dificuldade não foi calibrada com jogadores.
7. **Licenças do Piper e do espeak-ng.** Ambos são GPL-3.0. Uso interno apenas, por decisão do fundador em 2026-12-01. Não há release possível com esses componentes sem decisão adicional (ver seção 9).
8. **Latência de voz não medida no tempo de primeiro áudio.** O tempo do primeiro trecho foi medido para texto de duas frases. O tempo até o primeiro sample de áudio não foi medido.
9. **Uma sessão, um aparelho.** Todos os números de aparelho são de uma sessão em um Xiaomi 220333QL. Não se generalizam para os outros aparelhos de referência.

---

## 9. Licenças (CLAUDE.md, regra 4)

Resumo de `docs/third_party.md`. A lista completa, com fonte e versão, está lá.

| Componente | Licença | Situação |
| --- | --- | --- |
| Piper (`OHF-Voice/piper1-gpl`) | GPL-3.0 | Uso interno apenas, por decisão de 2026-12-01 |
| espeak-ng (fonemizador do Piper) | GPL-3.0 | Mesmo caso. Bloqueia release. |
| Kokoro-82M, pt-BR | Apache-2.0 nos pesos, mas o caminho pt-BR usa espeak-ng (GPL-3.0) | Bloqueado para app fechado |
| Voz `pt_BR-cadu-medium` | CC0 pelo cartão do modelo | Uso interno. Não muda a situação do Piper. |
| Voz `pt_BR-faber-medium` | Dataset CC0; modelo base Hi-Fi TTS com CC BY 4.0 | Exige atribuição, candidata |
| Voz `pt_BR-edresson-low` | CC BY-NC-SA 4.0 | **Não comercial. Bloqueada.** |
| Whisper (`ggml-base`) | MIT | Usada no spike |
| Qwen2.5-0.5B-Instruct | Apache-2.0 | Usado na amostra. Licença do arquivo do modelo no código-fonte ainda aberta (ADR 0006). |
| Common Voice | Não confirmada | Termos atuais não foram lidos |

**Decisão necessária do fundador:** o Piper e o espeak-ng bloqueiam o release. As opções registradas em `docs/third_party.md` são aceitar GPL-3.0 para o app, encontrar um fonemizador não GPL, ou manter o Piper só para testes. `TODO`: registrar a decisão.

---

## 10. Limitações e próximos passos

- Medições em um aparelho, uma sessão. Repetir com o protocolo de 3 repetições e registrar o modelo do aparelho.
- Medir PSS do motor inteiro nos três aparelhos de referência.
- Escolher o runtime de reconhecimento de fala (ADR 0005) e medir WER em gravações reais (fase 2).
- Medir a latência do primeiro áudio da voz e do primeiro trecho da Boca no aparelho.
- Construir o juiz por LLM para desenvolvimento e fazer a revisão manual da amostra da fase 4.
- Calibrar a dificuldade do gerador com partidas de jogadores.
- Avaliação de voz por ouvintes (kit da fase 7).
- Fases 5 (micro-modelo destilado) e 8 (orquestrador) ainda não começaram.

---

## Fontes

- `docs/measurements/2026-12-01-xiaomi-220333ql-session1.md`
- `docs/measurements/2026-12-01-stt-whisper-tuning-session2.md` (PR #49, ainda aberto)
- `docs/budget.md`, `docs/metrics.md`, `docs/STATUS.md`
- `docs/decisions/0002` a `0012`
- `docs/third_party.md`
- `training/reports/SAMPLE_phase4_control_report.md`, `SAMPLE_phase4_qwen_report.md`
- `training/reports/SYNTHETIC_SAMPLE_phase6_report.md`, `SYNTHETIC_SAMPLE_phase6gen_test_report.md`
- `training/reports/SYNTHETIC_world_batch_10000_FULL_RUN.md`, `SYNTHETIC_world_batch_10000_FULL_RUN.json`
