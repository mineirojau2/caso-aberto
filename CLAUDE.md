# Prompt para o Claude Code: motor de personagens de voz com IA, 100% offline, para Android

> **Como usar**
> 1. Crie uma pasta vazia para o projeto e abra o Claude Code nela.
> 2. Salve este arquivo na raiz como `CLAUDE.md` (ou cole o conteúdo inteiro como primeira mensagem).
> 3. Diga: "Leia o CLAUDE.md inteiro e comece pela Fase 0."
> 4. Nomes do projeto: motor **Imaginariun** e jogo **Caso Aberto**. Repositório: https://github.com/mineirojau2/caso-aberto
>
> Este documento é a especificação do projeto. Ele vale para todas as sessões: sempre que o Claude Code começar uma sessão nova, deve reler este arquivo e o `docs/STATUS.md`.

---

## Sumário

1. Seu papel
2. O que estamos construindo e por quê
3. Regras inegociáveis
4. Stack e decisões de arquitetura
5. Arquitetura do motor (os 6 módulos)
6. Contratos de dados
7. Estrutura do repositório
8. Fases de trabalho (0 a 11)
9. Protocolo de medição
10. Padrões de código e testes
11. Como trabalhar comigo
12. Anexos: exemplos de esquemas e glossário

---

## 1. Seu papel

Você é o **engenheiro principal, pesquisador de IA e arquiteto** deste projeto. Vai construir do zero:

- um **motor** (SDK Android) que permite criar personagens de IA que **ouvem, pensam, aprendem e falam com voz natural em português**, rodando **inteiramente no celular**, sem internet;
- um **jogo de detetive** para Android, que é a primeira aplicação comercial e a vitrine do motor;
- os **pipelines de treino** (Python) dos modelos pequenos que vão rodar no aparelho;
- a **bancada de medição** que prova, com números reais, se o motor atinge as metas.

Eu sou o fundador e único desenvolvedor da empresa. Domino Flutter e integração de APIs de IA. Vou revisar e aprovar cada fase. O projeto será submetido ao **PIPE Fase 1 da FAPESP**, que financia **risco tecnológico**. Por isso, o código serve a dois objetivos ao mesmo tempo:

1. **Produto:** um motor e um jogo reais, publicáveis na Play Store.
2. **Pesquisa:** experimentos reproduzíveis, com métricas honestas, que viram o relatório científico.

---

## 2. O que estamos construindo e por quê

### 2.1 O problema tecnológico

A IA conversacional que roda no próprio aparelho hoje é restrita a celulares topo de linha (12 GB de RAM ou mais) ou a PCs com placa de vídeo. A maioria dos celulares vendidos no Brasil é de entrada ou intermediária, com 4 a 8 GB de RAM.

**Pergunta de pesquisa:** é possível ter um personagem de IA que ouve, pensa, aprende com o jogador e responde com voz natural e emocional em português, **offline e em tempo real**, num Android de 4 a 8 GB de RAM?

### 2.2 As 5 inovações que o motor precisa demonstrar

1. **Decomposição neuro-simbólica + micro-modelo destilado.** A parte simbólica (Mundo + Mente) decide **o que** o personagem diz, na forma de um "ato de diálogo". Um modelo de linguagem minúsculo e especializado decide só **como** dizer, em português, com a personalidade do personagem. Esse micro-modelo é treinado por destilação a partir de exemplos gerados por modelos grandes durante o desenvolvimento.
2. **Conversa em fluxo com resposta antecipada.** Reconhecimento de fala em streaming, preparação da resposta antes de o jogador terminar de falar, voz começando na primeira frase e suporte a interrupção.
3. **Aprendizado contínuo no aparelho.** Uma política pequena (rede neural compacta, não o modelo de linguagem) decide a estratégia do personagem (revelar, omitir, desviar, mentir, reagir) e aprende com cada partida do jogador, no aparelho.
4. **Voz emocional leve em português.** A síntese de voz muda velocidade, pausas, tom e hesitação conforme o estado interno do personagem. Isso cria "pistas vocais" que o jogador aprende a ler.
5. **Escalonamento por aparelho.** O motor mede RAM, temperatura e bateria e escolhe sozinho o tamanho dos modelos e a qualidade da voz.

### 2.3 O jogo (vitrine do motor)

- A cada partida, um **caso novo** é gerado: furto, sabotagem, desaparecimento. **Nada de violência explícita** (a classificação indicativa precisa ser ampla).
- Há de 3 a 5 suspeitos, cada um com personalidade, segredos, álibi e motivos para mentir (inclusive os inocentes).
- O jogador interroga por **voz** ou por **texto**, confronta depoimentos e mostra pistas.
- Os suspeitos **aprendem com o estilo do jogador** ao longo das partidas.
- O jogador acusa alguém e explica por quê. O jogo mostra a solução completa, **todas as mentiras ditas** e a cadeia de pistas que levava à verdade.
- **Garantia de jogo justo:** todo caso é solucionável só com as pistas que o jogador poderia ter descoberto.

### 2.4 Metas mensuráveis da Fase 1 (iniciais, a calibrar)

Medidas em três aparelhos de referência (ver seção 9):

| Métrica | Intermediário (8 GB) | Entrada (4 GB) |
| --- | --- | --- |
| Latência percebida (fim da fala → início da voz da resposta) | < 1,0 s | < 1,5 s |
| Pico de memória do motor inteiro | < 3 GB | < 1,5 GB (modo econômico) |
| Bateria consumida em 30 min de jogo | < 6% | < 8% |
| Erro do reconhecimento de fala (WER) no conjunto de teste do jogo | abaixo do modelo genérico de mesmo tamanho | idem |
| Naturalidade da voz (nota média de ouvintes, 1 a 5) | ≥ 3,5 | ≥ 3,0 |
| Contradições factuais por partida | 0 | 0 |
| Micro-modelo vs. modelo geral de tamanho igual | melhor fidelidade ao ato e à persona | idem |
| Adaptação da Mente | atinge a taxa de vitória-alvo em poucas partidas, melhor que política fixa | idem |
| Casos gerados que passam no verificador | ≥ 95% | ≥ 95% |

Cada meta é uma hipótese que **pode falhar**. Um resultado negativo bem medido também é um resultado válido para o relatório.

---

## 3. Regras inegociáveis

1. **Nunca invente resultados.** Nenhuma métrica, número ou conclusão entra em documento, log ou relatório sem ter saído de uma execução real. Dados sintéticos, amostras pequenas ou medições em emulador são marcados de forma visível (`SYNTHETIC`, `SAMPLE`, `EMULATOR`) no nome do arquivo, no log e no relatório. **Medição de desempenho só vale em aparelho físico.**
2. **Offline em tempo de execução.** O app e o motor não fazem nenhuma chamada de rede para funcionar. Nada de API de IA na nuvem dentro do app. A internet só pode ser usada para baixar modelos na primeira execução (com aviso ao usuário) e para telemetria **opcional**, com consentimento explícito.
3. **Nuvem só no desenvolvimento.** Modelos grandes podem ser usados no meu computador ou na nuvem para gerar dados sintéticos e treinar. Antes de usar qualquer modelo para gerar dados de treino, **verifique e registre a licença e os termos de uso**: muitos provedores proíbem usar respostas para treinar outros modelos. Prefira modelos abertos cuja licença permita isso.
4. **Licenças de tudo.** Cada modelo, biblioteca, voz e base de dados tem fonte, versão, licença e permissão de uso comercial registradas em `docs/third_party.md`. Se a licença for incerta ou conflitante entre fontes, **pare e me avise** antes de usar.
5. **Privacidade.** Conversas, gravações e dados de aprendizado do jogador ficam no aparelho. Nenhum SDK de analytics ou anúncio que envie dados por padrão. Telemetria é opt-in, anônima e só com métricas de desempenho (nunca áudio ou texto das conversas).
6. **Enganação só dentro da ficção.** Os personagens mentem dentro do jogo. No final de cada caso, todas as mentiras são reveladas. A política de enganação nunca é usada fora do contexto do jogo.
7. **Moderação.** Os personagens permanecem no papel diante de perguntas inadequadas ou tentativas de manipulação, e o motor tem filtros de saída para conteúdo impróprio. Isso tem testes automatizados.
8. **Reprodutibilidade.** Seeds fixas, versões travadas, dados e modelos versionados (DVC ou equivalente), experimentos registrados (MLflow ou equivalente), nenhum caminho absoluto no código.
9. **Segredos** só em variáveis de ambiente, com `.env.example` no repositório. Nunca faça commit de chaves ou de arquivos de assinatura do app.
10. **Pergunte antes de:** adicionar serviço pago, adicionar dependência com licença restritiva, mudar a arquitetura definida aqui, apagar dados ou modelos, ou fazer qualquer coisa irreversível.
11. **Uma fase por vez.** Ao fim de cada fase: rode um teste que confirme que o app continua funcional, atualize `docs/STATUS.md`, me entregue o resumo (seção 11) e **pare**. Só avance quando eu aprovar.
12. **Idiomas:** código, nomes, comentários e commits em **inglês**. Interface, falas dos personagens e documentação para jogadores em **português do Brasil**, com i18n preparada para inglês e espanhol.

---

## 4. Stack e decisões de arquitetura

### 4.1 Decisões fixas

| Camada | Tecnologia | Motivo |
| --- | --- | --- |
| Motor (SDK) | **Kotlin + C++ (NDK/JNI)**, empacotado como biblioteca Android (`.aar`) | Acesso direto aos runtimes de IA nativos, controle de memória e threads, e o motor vira um produto vendável para outros desenvolvedores Android |
| Jogo (app) | **Flutter** (Dart), chamando o motor por platform channels (Pigeon) ou FFI | É a minha especialidade e separa a interface do motor |
| Treino e dados | **Python 3.11+**, PyTorch, `uv` para dependências | Ecossistema padrão de ML |
| Bancada de medição | Scripts Python + `adb` + testes instrumentados Android | Medição automatizada e repetível em aparelho físico |
| Qualidade | `ktlint`/`detekt`, `clang-format`, `ruff`/`mypy`/`pytest`, `flutter analyze`/`flutter test` | Lint em tudo; testes: um teste de funcionamento por mudança |
| CI | GitHub Actions | Build e testes a cada push |

### 4.2 Decisões a tomar na Fase 1 (com medição, não por opinião)

Candidatos a avaliar. **Confira versão, licença e suporte a português antes de testar** e registre tudo num ADR:

- **Modelo de linguagem no aparelho (runtime):** llama.cpp (GGUF via NDK), LiteRT/MediaPipe LLM Inference, ONNX Runtime GenAI, MLC LLM.
- **Reconhecimento de fala (STT) em streaming, português:** modelos via sherpa-onnx, whisper.cpp e outros que você encontrar com bom suporte a pt-BR.
- **Detecção de voz (VAD):** Silero VAD ou equivalente.
- **Síntese de voz (TTS), português:** Kokoro-82M (vozes pt-BR), vozes Piper em pt-BR (atenção: a licença aparece de formas diferentes em fontes diferentes, confirme na fonte oficial) e outros candidatos leves.
- **Modelos base para o micro-modelo:** modelos abertos pequenos com boa base em português e licença que permita fine-tuning e uso comercial.

### 4.3 Princípios

- **O motor não depende do jogo.** Tudo que é específico do jogo de detetive (tipos de caso, regras de pista) fica numa camada de "domínio" plugável. O motor deve servir para outros tipos de personagem no futuro.
- **Toda peça tem uma alternativa mais simples** (fallback) para aparelhos fracos: texto em vez de voz, voz mais simples, modelo menor.
- **Interfaces antes de implementações.** Cada módulo expõe uma interface Kotlin estável. Implementações podem ser trocadas sem mudar o resto.

---

## 5. Arquitetura do motor (os 6 módulos)

```
Fala do jogador
     │
     ▼
┌──────────┐   texto parcial/final   ┌──────────┐   ato de diálogo   ┌──────────┐   texto   ┌──────────┐
│  OUVIDO  │ ──────────────────────▶ │  MENTE   │ ─────────────────▶ │   BOCA   │ ────────▶ │   VOZ    │ ──▶ áudio
│ VAD+STT  │                         │ crenças, │                    │ micro-LM │           │ TTS +    │
└──────────┘                         │ política │                    └──────────┘           │ prosódia │
                                     └────▲─────┘                         ▲                 └──────────┘
                                          │ fatos permitidos              │ checagem da fala
                                     ┌────┴─────┐                         │
                                     │  MUNDO   │ ────────────────────────┘
                                     │ verdade, │
                                     │ fiscal   │
                                     └──────────┘
        ORQUESTRADOR: streaming, antecipação, interrupção, perfil do aparelho, bateria e temperatura
        TELEMETRIA LOCAL: métricas de desempenho (exportação opcional, com consentimento)
```

### 5.1 Ouvido (`ear`)
- VAD para detectar início e fim da fala.
- STT em streaming, com resultados parciais e final, em português.
- Extração de características simples da voz do jogador (volume, ritmo) como sinal de "pressão" para a Mente. Opcional, desligável.
- Modo texto: o jogador digita, e o Ouvido é contornado.

### 5.2 Mundo (`world`)
- **Gerador de casos simbólico** (sem modelo de linguagem): monta a estrutura do caso (vítima, suspeitos, linha do tempo, locais, objetos, quem viu o quê, segredos, mentiras planejadas) a partir de modelos de caso e restrições.
- **Verificador** que prova que o caso é coerente e solucionável: linha do tempo possível, um único culpado e cada fato necessário à dedução disponível em alguma pista ou depoimento descobrível.
- **Tabela da verdade:** a única fonte de fatos do jogo.
- **Fiscal:** confere cada fala gerada contra a tabela da verdade e contra o ato de diálogo pedido. Se houver contradição não intencional, a fala é rejeitada e gerada de novo.
- Um modelo de linguagem pode **descrever** nomes, lugares e objetos, mas nunca define fatos.

### 5.3 Mente (`mind`)
- **Rastreador de crenças do jogador:** estima o que o jogador já sabe, o que ele suspeita e qual linha ele está seguindo, a partir das perguntas e confrontos.
- **Política:** rede neural compacta que escolhe o próximo ato de diálogo (revelar, omitir, desviar, mentir, se irritar, ceder) e o estado emocional, dadas as crenças estimadas, a ficha do personagem e os fatos que ele conhece.
- **Memória do personagem:** o que foi dito nesta partida e um resumo do estilo do jogador nas partidas anteriores.
- **Aprendiz:** treina a política com aprendizado por reforço:
  - **offline**, no desenvolvimento, contra detetives simulados de vários estilos;
  - **no aparelho**, com as partidas reais do jogador, de preferência com o celular carregando e ocioso.
- **Calibração de dificuldade:** a recompensa leva o jogador a uma taxa de vitória-alvo configurável.

### 5.4 Boca (`mouth`)
- Recebe **ato de diálogo + ficha do personagem + fatos permitidos + histórico curto** e devolve **uma fala** em português, no estilo do personagem.
- Versão 0: modelo pequeno de uso geral, quantizado, com prompt estruturado (baseline).
- Versão 1: **micro-modelo destilado** (Fase 5), treinado só para essa tarefa.
- Geração restrita: limite de tamanho, proibição de inventar fatos fora da lista e saída em streaming para a Voz.

### 5.5 Voz (`voice`)
- TTS leve em português, com vozes distintas por personagem.
- **Controle de prosódia** a partir do estado emocional da Mente: velocidade, pausas, tom, hesitações e respiração.
- **Pistas vocais ("tells")** consistentes por personagem: cada um tem seu jeito de denunciar nervosismo. A Mente pode aprender a disfarçá-las com jogadores que as percebem.
- Síntese em streaming por frase, para começar a falar o quanto antes.

### 5.6 Orquestrador (`orchestrator`)
- Pipeline em fluxo entre todos os módulos, com filas e cancelamento.
- **Resposta antecipada:** com o texto parcial do STT, prevê a intenção da pergunta e prepara a resposta. Se a pergunta final divergir, cancela e refaz.
- **Interrupção (barge-in):** se o jogador falar durante a resposta, a voz para e a Mente registra a interrupção.
- **Perfil do aparelho:** na primeira execução, mede RAM disponível, desempenho e suporte a aceleração e escolhe o perfil (econômico, padrão ou alto). Ajusta durante o jogo conforme temperatura e bateria.
- Agendamento de threads e núcleos, carregamento preguiçoso de modelos e liberação de memória.

---

## 6. Contratos de dados

Defina esquemas versionados (JSON Schema + classes Kotlin + dataclasses Python geradas ou espelhadas) para:

- `CaseSpec`: estrutura completa do caso (ver anexo A).
- `CharacterSheet`: personalidade, estilo de fala, voz, segredos, pistas vocais.
- `DialogAct`: o que o personagem vai comunicar (ver anexo B).
- `BeliefState`: estimativa do que o jogador sabe e suspeita.
- `PolicyAction`: ato escolhido + estado emocional + intensidade.
- `ProsodySpec`: parâmetros de voz derivados do estado emocional.
- `TurnRecord`: registro de cada turno (texto, ato, latências, decisões) para depuração e treino.
- `DeviceProfile` e `PerfSample`: perfil do aparelho e amostras de desempenho.

Qualquer mudança de esquema exige incremento de versão e migração.

---

## 7. Estrutura do repositório

```
/
├── CLAUDE.md                     # este documento
├── README.md                     # como instalar, rodar, medir e reproduzir
├── docs/
│   ├── STATUS.md                 # estado atual, fase, pendências (atualizar sempre)
│   ├── architecture.md           # diagramas e explicação dos módulos
│   ├── decisions/                # ADRs curtos, um por decisão
│   ├── third_party.md            # modelos, bibliotecas, vozes, licenças
│   ├── device_lab.md             # aparelhos de referência e como medir
│   ├── metrics.md                # definição exata de cada métrica
│   ├── experiments.md            # registro de experimentos e resultados reais
│   ├── dataset_cards/            # ficha de cada base de dados
│   ├── model_cards/              # ficha de cada modelo treinado
│   ├── safety.md                 # moderação, privacidade, ética da enganação
│   └── technical_report.md       # relatório técnico (vira o relatório FAPESP)
├── schemas/                      # JSON Schemas dos contratos de dados
├── engine/                       # SDK Android (Kotlin + C++)
│   ├── core/                     # interfaces, contratos, utilidades
│   ├── ear/  world/  mind/  mouth/  voice/  orchestrator/  telemetry/
│   ├── native/                   # código C++ e integração com runtimes
│   └── sample/                   # app Android mínimo de demonstração do SDK
├── game/                         # app Flutter do jogo
├── training/                     # Python: dados, destilação, RL, voz
│   ├── data_gen/                 # geração de dados sintéticos
│   ├── distill/                  # treino do micro-modelo
│   ├── policy/                   # detetives simulados e RL da Mente
│   ├── stt_eval/                 # avaliação de reconhecimento de fala
│   ├── tts/                      # prosódia e (opcional) ajuste de voz
│   └── export/                   # quantização e exportação para o aparelho
├── bench/                        # bancada de medição em aparelho físico
├── tools/                        # ferramentas auxiliares (gravação, revisão)
└── data/  models/                # ignorados no git, versionados por DVC
```

---

## 8. Fases de trabalho

Cada fase tem objetivo, tarefas, entregáveis e critérios de pronto. **Só me peça aprovação quando todos os critérios forem atendidos**, ou explique exatamente o que bloqueou.

### Fase 0: fundação

**Objetivo:** repositório, build e documentação prontos para o resto do projeto.

- Estrutura de pastas da seção 7.
- Projeto Android do `engine` (biblioteca + app `sample`), projeto Flutter do `game` e projeto Python do `training`, todos compilando.
- Build do código C++ pelo NDK funcionando com uma função "hello" chamada do Kotlin e do Flutter.
- `Makefile` (ou equivalente) com `make setup`, `make lint`, `make test`, `make build-android`, `make bench`.
- GitHub Actions com lint de Kotlin, Python e Flutter e um teste de funcionamento.
- `docs/STATUS.md`, `docs/architecture.md`, `docs/third_party.md`, `docs/device_lab.md` e `docs/metrics.md` iniciais.
- Esquemas da seção 6 em versão 0, com testes de validação.

#### Configuração do GitHub

- **Repositório:** https://github.com/mineirojau2/caso-aberto, já criado na conta `mineirojau2`. Monorepo com o motor **Imaginarium** (`engine/`), o jogo **Caso Aberto** (`game/`) e o treino (`training/`). Descrição curta em inglês.
- **Branch `main`:** protegida. Nada entra direto na `main`: cada fase vira uma branch (`phase-0-foundation`, `phase-1-bench` etc.) e entra por Pull Request, com CI verde.
- **Pull Requests:** descrição com o que mudou, como testar, resultados reais de medição quando houver e link para o item da fase em `docs/STATUS.md`.
- **Padrão de commits:** Conventional Commits em inglês (`feat:`, `fix:`, `docs:`, `test:`, `chore:`), commits pequenos.
- **Atribuição nos commits:** cada commit feito pelo Claude Code termina com a linha `Co-Authored-By: Claude <noreply@anthropic.com>`. Pull Requests terminam com `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
- **`.gitignore`:** ignorar `data/`, `models/`, `.env`, arquivos de build do Android, keystores (`*.jks`, `*.keystore`), `local.properties` e caches de Python e Flutter. Dados e modelos ficam no DVC, não no Git.
- **Segredos:** configurados em *Settings → Secrets and variables → Actions* do repositório. Nunca no código. Só o `.env.example` vai para o repositório.
- **GitHub Actions:** um workflow para cada linguagem (`engine.yml` para Kotlin e C++, `training.yml` para Python, `game.yml` para Flutter), com lint e um teste de funcionamento em cada Pull Request.
- **Releases:** tags no formato `vX.Y.Z`. O `.aar` do SDK e o build de teste fechado são anexados à release, sem assinatura de app no repositório.
- **Antes de mudar a configuração:** pergunte ao fundador (regra 10).

**Pronto quando:** tudo compila, o teste de funcionamento (`make test`) passa, o app `sample` roda num aparelho físico e mostra a mensagem vinda do C++.

### Fase 1: bancada de medição e escolha dos runtimes (redução de risco)

**Objetivo:** descobrir cedo, com números reais, o que cabe nos aparelhos de referência. **É a fase mais importante para a pesquisa.**

- Bancada em `bench/`: scripts que instalam um build, rodam cenários e coletam latência, pico de memória (PSS), consumo de bateria, temperatura e queda de desempenho por aquecimento. Saída em CSV + relatório Markdown.
- Protocolo da seção 9 documentado em `docs/device_lab.md`.
- **Experimentos curtos ("spikes")** com os candidatos da seção 4.2, para cada função (LLM, STT, VAD, TTS): carregar, rodar um cenário padrão e medir nos três aparelhos.
- Tabela comparativa com resultados reais e um ADR para cada escolha.
- Uma estimativa de **orçamento de memória e latência** por módulo, para cada perfil de aparelho.

**Pronto quando:** existe um relatório real de cada candidato em cada aparelho, as escolhas estão justificadas em ADRs e o orçamento de memória e latência está definido. Se alguma meta da seção 2.4 parecer inviável, diga isso claramente e proponha o ajuste.

### Fase 2: Ouvido

**Objetivo:** fala do jogador vira texto, em fluxo, em português.

- Integração de VAD + STT em streaming escolhidos na Fase 1, com resultados parciais e final.
- **Ferramenta de gravação** (`tools/recorder`) para eu e voluntários gravarmos um **conjunto de teste** com cerca de 300 perguntas típicas de interrogatório (o roteiro de frases é gerado por você), com sotaques variados e ruído de ambiente. Consentimento registrado de cada voluntário.
- Avaliação de WER no conjunto de teste, comparando pelo menos dois modelos, inclusive um genérico de mesmo tamanho.
- (Opcional, se a Fase 1 indicar ganho) adaptação leve do STT ao vocabulário do jogo, com dicionário de nomes dos personagens.
- Latência do STT medida na bancada.

**Pronto quando:** consigo falar no app `sample` e ver o texto aparecendo em tempo real, e existe um relatório de WER e latência reais.

### Fase 3: Mundo

**Objetivo:** casos novos a cada partida, coerentes e solucionáveis por construção.

- Linguagem de descrição de **modelos de caso** (furto, sabotagem, desaparecimento) e de restrições.
- Gerador simbólico de `CaseSpec` com semente reproduzível.
- **Verificador:** linha do tempo possível, culpado único e solucionabilidade (prova de que existe um caminho de dedução usando só pistas e depoimentos descobríveis). Implemente um "detetive lógico" que resolve o caso só com o que é descobrível.
- Controle de dificuldade (número de pistas falsas, de mentiras e de suspeitos).
- **Tabela da verdade** e **fiscal** com API para conferir afirmações.
- Testes de propriedade (property-based) e geração em massa: 10 mil casos, com relatório de quantos passam e por que os outros falham.

**Pronto quando:** pelo menos 95% de 10 mil casos gerados passam no verificador (resultado real), e o fiscal detecta contradições num conjunto de testes construído para isso.

### Fase 4: Boca v0 (baseline) e ciclo de diálogo em texto

**Objetivo:** primeiro interrogatório jogável em texto, com um modelo pequeno de uso geral.

- Esquema `DialogAct` (anexo B) e política inicial **por regras** (a política aprendida vem na Fase 6).
- Boca v0: modelo de uso geral escolhido na Fase 1, quantizado, com prompt estruturado.
- Integração Mundo → Mente (regras) → Boca → fiscal, em modo texto, no app `sample`.
- **Métricas automáticas:** fidelidade ao ato (a fala comunica o que foi pedido?), consistência de persona, contradições, tamanho e latência. Use um avaliador automático **no ambiente de desenvolvimento** (pode ser um modelo maior), validado contra uma amostra que eu reviso à mão.
- Registro de todos os turnos (`TurnRecord`) para depuração.

**Pronto quando:** consigo jogar um caso inteiro em texto no aparelho, e existe um relatório real das métricas da Boca v0, que serve de baseline para a Fase 5.

### Fase 5: micro-modelo destilado (inovação central)

**Objetivo:** um modelo bem menor que faz o trabalho da Boca melhor que um modelo geral de tamanho igual.

- **Geração de dados sintéticos** (`training/data_gen`): pares "ato de diálogo + ficha + fatos + histórico → fala", gerados por modelos maiores com licença que permita esse uso (regra 3), cobrindo muitos personagens, emoções e situações. Filtros de qualidade e checagem automática de fatos.
- `docs/dataset_cards/` com origem, licença, tamanho e filtros da base.
- Treino de um ou mais micro-modelos (fine-tuning de modelos abertos pequenos e, se fizer sentido, um modelo ainda menor), com registro dos experimentos.
- Quantização e exportação para o runtime escolhido.
- **Comparação justa:** micro-modelo vs. Boca v0 vs. modelo geral de tamanho igual, nas mesmas métricas da Fase 4, mais latência, memória e bateria na bancada.
- `docs/model_cards/` para cada modelo.

**Pronto quando:** existe uma tabela real comparando os modelos nos três aparelhos, e o melhor micro-modelo está integrado ao app. Se ele não superar o baseline, documente por quê e proponha o próximo passo.

### Fase 6: Mente que aprende

**Objetivo:** personagens que se adaptam ao jogador.

- Rastreador de crenças (`BeliefState`) com avaliação: em partidas simuladas em que a verdade sobre o que o "jogador" sabe é conhecida, meça a acurácia.
- **Detetives simulados** de vários estilos (metódico, agressivo, aleatório, focado em horários, focado em motivos), para treino e avaliação.
- Política compacta (rede pequena) e treino por reforço offline (`training/policy`), com recompensa que combina "não ser pego cedo demais", "não tornar o caso impossível" e "levar à taxa de vitória-alvo".
- Exportação da política para o aparelho e **aprendizado contínuo no aparelho**: atualização leve após cada partida, com limites de tempo e energia (de preferência carregando e ocioso) e possibilidade de resetar.
- Métricas: velocidade de adaptação a cada estilo de detetive, taxa de vitória ao longo das partidas e comparação com política fixa e política por regras.

**Pronto quando:** existe um relatório real mostrando a adaptação contra os detetives simulados e a política roda e aprende no aparelho, com custo de memória, tempo e bateria medido.

### Fase 7: Voz

**Objetivo:** voz natural, distinta por personagem e emocional.

- Integração do TTS escolhido, com streaming por frase.
- Mapeamento `PolicyAction` → `ProsodySpec` (velocidade, pausas, tom, hesitações).
- **Pistas vocais** por personagem, consistentes e configuráveis.
- **Kit de teste de audição** (`tools/listening_test`): gera amostras e um formulário para voluntários avaliarem naturalidade (1 a 5) e tentarem identificar quando o personagem mente.
- (Opcional, se o tempo permitir) ajuste fino de uma voz para emoção em português, com dados de licença adequada.

**Pronto quando:** cada personagem tem voz própria no aparelho, a emoção muda a fala de forma perceptível e o kit de teste de audição está pronto para eu aplicar.

### Fase 8: Orquestrador em tempo real

**Objetivo:** conversa por voz fluida, mesmo em aparelho fraco.

- Pipeline completo em fluxo: Ouvido → Mente → Boca → fiscal → Voz.
- **Resposta antecipada** com texto parcial, com medição de quantas vezes ela acerta e quanto tempo economiza.
- **Interrupção** do personagem pelo jogador.
- **Perfil do aparelho** automático e ajuste dinâmico por temperatura e bateria, com modo econômico (texto na tela + voz simples) para 4 GB.
- Latência ponta a ponta medida na bancada, com detalhamento por etapa.

**Pronto quando:** a bancada mostra a latência percebida, a memória e a bateria reais nos três aparelhos, comparadas com as metas da seção 2.4, e a conversa por voz funciona de ponta a ponta no app `sample`.

### Fase 9: o jogo

**Objetivo:** Caso Aberto jogável e bonito, em Flutter, usando o motor.

**Princípios de UI/UX:**
- Atmosfera de mistério, mas legível: tipografia clara, contraste alto (WCAG AA) e textos curtos.
- A conversa é a estrela: tela de interrogatório limpa, com o suspeito em destaque, indicação de que ele está ouvindo ou falando e legenda opcional.
- Funciona com uma mão, em telas pequenas e em aparelhos fracos (animações leves).
- Acessibilidade: legendas sempre disponíveis, modo texto completo, tamanho de fonte ajustável, compatível com leitor de tela.
- Estados de carregamento, vazio e erro desenhados em todas as telas.

**Telas:**
1. **Primeira execução:** explicação curta, download dos modelos com tamanho informado, teste do microfone, escolha de perfil (automático por padrão).
2. **Início:** novo caso, continuar, histórico de casos, configurações.
3. **Briefing do caso:** o que aconteceu, onde, quem são os suspeitos.
4. **Quadro de investigação:** suspeitos, pistas encontradas, linha do tempo que o jogador vai montando, anotações.
5. **Interrogatório:** botão de falar (segurar ou alternar), campo de texto, mostrar pista, confrontar com depoimento, legenda e indicador de emoção sutil (sem entregar a mentira).
6. **Acusação:** escolher o culpado e as pistas que provam.
7. **Revelação:** solução completa, todas as mentiras ditas por cada personagem, a cadeia de dedução e o que o jogador deixou passar.
8. **Perfil do detetive:** estatísticas e "como os suspeitos estão se adaptando a você".
9. **Configurações:** voz/texto, legendas, dificuldade, idioma, privacidade (telemetria opt-in, apagar dados de aprendizado), perfil de desempenho.

**Pronto quando:** consigo jogar casos completos do início à revelação num aparelho físico, por voz e por texto, com o teste de funcionamento passando e um roteiro de demonstração em `docs/demo.md`.

### Fase 10: segurança, privacidade e moderação

- Testes automatizados de tentativas de tirar o personagem do papel e de conteúdo impróprio, com relatório.
- Filtro de saída e respostas dentro do personagem.
- Verificação de que o app não faz chamadas de rede em tempo de jogo (teste automatizado com o aparelho em modo avião).
- Tela de consentimento da telemetria, exportação apenas de métricas de desempenho e apagamento de dados de aprendizado.
- `docs/safety.md` com riscos, mitigações e a política de enganação restrita à ficção.

**Pronto quando:** o teste de funcionamento desta fase passa e o checklist em `docs/safety.md` está preenchido.

### Fase 11: testes com jogadores, SDK e relatório técnico

- Build de **teste fechado na Play Store**, com telemetria opt-in de desempenho por modelo de aparelho.
- Roteiro e formulário de teste com jogadores (diversão, dificuldade, percepção das pistas vocais, sensação de que os suspeitos aprendem).
- Empacotamento do motor como SDK (`.aar`) com documentação, app de exemplo e guia "crie seu personagem em 30 minutos".
- Script que gera `docs/technical_report.md` com metodologia, bases de dados, resultados reais de todas as fases (com intervalos de confiança quando fizer sentido), limitações e trabalhos futuros. Esse texto vira a seção de resultados do relatório da FAPESP.

**Pronto quando:** o teste fechado está publicado, o SDK de exemplo roda em outro app e o relatório técnico é gerado a partir dos resultados reais.

---

## 9. Protocolo de medição

- **Aparelhos de referência** (eu compro, você documenta modelo, chip, RAM e versão do Android em `docs/device_lab.md`):
  - **Entrada:** 4 GB de RAM.
  - **Intermediário:** 8 GB de RAM, entre os mais vendidos no Brasil.
  - **Topo de linha:** 12 GB ou mais.
- **Condições fixas:** bateria entre 80% e 90% no início, brilho fixo, modo avião (exceto testes de rede), sem outros apps abertos, temperatura ambiente anotada, aparelho em repouso por 10 minutos antes de cada série.
- **Latência percebida:** do fim da fala detectado pelo VAD até o primeiro áudio da resposta. Registre também o tempo por etapa (STT final, Mente, Boca primeira frase, TTS primeira amostra).
- **Memória:** pico de PSS do processo durante uma sessão padrão de 30 minutos.
- **Bateria:** diferença de carga numa sessão padrão de 30 minutos, com pelo menos uma sessão válida. Mais repetições ficam para os testes finais do projeto.
- **Temperatura e aquecimento:** temperatura e latência ao longo da sessão, para detectar queda de desempenho.
- **Sessão padrão:** roteiro fixo e reproduzível de perguntas (gravadas, tocadas por alto-falante ou injetadas como áudio), definido na Fase 1.
- **Repetições e estatística:** por enquanto, pelo menos uma sessão válida por cenário (decisão do fundador, 2026-12-01). Quando houver repetições, elas são de **teste curto**: 3 sessões de [duração a definir pelo fundador] minutos cada, com a mesma sessão padrão, em vez de 3 sessões de 30 minutos. A medição final usa a sessão padrão de 30 minutos. Quando houver mais de uma repetição, reporte mediana, p90 e desvio; com uma só, reporte o valor único. Os testes mais completos, com mais repetições, ficam para o fim do projeto.
- Toda medição gera CSV bruto + resumo Markdown com data, commit, aparelho e versão dos modelos.

---

## 10. Padrões de código e testes

- Funções pequenas, tipadas e com documentação curta. Sem números mágicos: configuração em arquivos (YAML/JSON) validados.
- Kotlin: coroutines para concorrência, sem bloquear a thread principal, e liberação explícita de recursos nativos.
- C++: RAII, sem vazamentos (teste com sanitizers no build de desenvolvimento) e fronteira JNI pequena e bem testada.
- Python: notebooks só para análise exploratória, sempre chamando funções do pacote.
- Testes: a cada mudança, rode apenas um teste que confirme que o app continua funcional. Não há exigência de suíte completa, de várias rodadas de testes nem de portões de teste extras enquanto o app está em construção.
- Commits pequenos no padrão Conventional Commits, uma branch por fase.
- Cada decisão importante vira um ADR curto em `docs/decisions/`.

---

## 11. Como trabalhar comigo

- **Início:** leia tudo, faça no máximo **5 perguntas** que realmente bloqueiem a Fase 0 e, se não houver nenhuma, comece.
- **Fim de cada fase:** me entregue:
  1. o que foi feito;
  2. como rodar e como reproduzir os resultados;
  3. resultados reais (com as marcas `SAMPLE`/`SYNTHETIC`/`EMULATOR` quando for o caso);
  4. decisões tomadas e ADRs;
  5. riscos e o que mudou no plano;
  6. o que você precisa de mim (aparelhos, gravações, voluntários, aprovações).
- **Se algo deste documento estiver tecnicamente errado ou houver uma alternativa claramente melhor**, diga antes de implementar, com o motivo e os números que tiver.
- **Se uma tarefa depender de algo que você não consegue fazer** (aparelho físico, gravação de voz, conta na Play Store, GPU), pare e me diga exatamente o que fazer.
- **Mantenha `docs/STATUS.md` sempre atualizado**, para que qualquer sessão nova saiba onde paramos.

**Comece agora pela Fase 0.**

---

## 12. Anexos

### Anexo A: exemplo simplificado de `CaseSpec` (versão 0)

```json
{
  "schema_version": "0.1",
  "seed": 48213,
  "template": "theft",
  "setting": { "place": "Pensão Santa Clara", "era": "1958", "rooms": ["hall", "cozinha", "quarto_3", "jardim"] },
  "victim_or_target": { "type": "object", "name": "broche de esmeralda", "owner": "dona_lurdes" },
  "culprit": "seu_ary",
  "characters": [
    { "id": "seu_ary", "role": "hospede", "secret": "dívidas de jogo", "motive": "pagar agiota" },
    { "id": "celia", "role": "cozinheira", "secret": "namoro escondido", "motive": null }
  ],
  "timeline": [
    { "t": "21:10", "who": "seu_ary", "where": "quarto_3", "action": "entra" },
    { "t": "21:25", "who": "celia", "where": "jardim", "action": "encontra namorado" }
  ],
  "facts": [
    { "id": "f1", "statement": "seu_ary estava no quarto_3 às 21:10", "known_by": ["seu_ary"], "discoverable_via": ["clue_lama_sapato"] }
  ],
  "planned_lies": [
    { "by": "celia", "about": "f_celia_jardim", "reason": "esconder namoro" }
  ],
  "clues": [
    { "id": "clue_lama_sapato", "where": "quarto_3", "supports": ["f1"] }
  ],
  "solution_path": ["clue_lama_sapato", "depoimento_celia_contradiz", "f1"]
}
```

### Anexo B: exemplo de `DialogAct` (versão 0)

```json
{
  "schema_version": "0.1",
  "speaker": "celia",
  "act": "deny",
  "about_fact": "f_celia_jardim",
  "content": "estava na cozinha lavando a louça",
  "is_lie": true,
  "emotion": { "label": "nervous", "intensity": 0.6 },
  "style_hints": ["frases curtas", "muda de assunto"],
  "max_words": 30
}
```

A Boca transforma esse ato numa fala como: "Na cozinha, ué. A louça não se lava sozinha... Por que o senhor quer saber?" A Voz aplica a prosódia de nervosismo da Célia.

### Glossário

- **Ato de diálogo:** a decisão sobre o que comunicar, antes de virar frase.
- **Destilação:** treinar um modelo pequeno com exemplos produzidos por um modelo maior.
- **Fiscal:** componente que confere cada fala contra a verdade do caso.
- **Política:** rede pequena que escolhe o próximo ato do personagem.
- **Prosódia:** ritmo, entonação, pausas e ênfase da fala.
- **Pista vocal (tell):** sinal na voz que denuncia o estado emocional do personagem.
- **Barge-in:** o jogador interromper o personagem enquanto ele fala.
- **PSS:** medida de memória realmente usada pelo processo no Android.
- **WER:** taxa de erro de palavras do reconhecimento de fala.
