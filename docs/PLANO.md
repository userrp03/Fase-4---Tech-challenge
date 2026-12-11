# Plano do projeto

Tech Challenge Fase 4 (FIAP): monitoramento multimodal de pacientes. Cada etapa termina com
revisão antes de seguir para a próxima, e cada etapa entrega algo que roda sozinho.

## Requisitos do enunciado × etapas

O enunciado tem 3 entregas técnicas, um objetivo de fusão e 2 entregáveis finais.

| Requisito do enunciado | Etapa |
|---|---|
| **3. Detecção de anomalias** (vitais, prescrições, movimentação) e **alertas automáticos** | 1 |
| **2. Análise de áudio** (Azure Speech to Text, Azure Text Analytics, voz) | 2 |
| **1. Análise de vídeo** (pose, YOLOv8, relatório de desvios) | 3 |
| **Objetivo:** fusão de texto, áudio e vídeo; fluxo final do alerta à equipe médica | 4 |
| **Entregáveis:** relatório técnico e vídeo de até 15 min | 5 |

A Etapa 0 (fundação) não aparece no enunciado, mas todas as outras dependem dela.

## Etapas

| # | Etapa | Depende de | Estado |
|---|---|---|---|
| 0 | **Fundação**: camadas, configuração, qualidade, CI, download de dados | nada | concluída |
| 1 | **Anomalias + alertas** (item 3): vitais, prescrições, movimento, evolução, alertas e um pipeline que roda tudo | só dos dados públicos | em andamento |
| 2 | **Áudio** (item 2): Azure STT + Language, características vocais, eventos respiratórios | recursos Azure | pendente |
| 3 | **Vídeo** (item 1): YOLOv8-pose (postura), YOLOv8 (zonas), relatório automático | modelos YOLO | pendente |
| 4 | **Fusão multimodal**: junta os achados de vídeo, áudio e anomalias por paciente e janela de tempo | etapas 1, 2 e 3 | pendente |
| 5 | **Relatório técnico e vídeo de demonstração** | tudo | pendente |
| extra | API, dashboard e Docker | etapa 4 | opcional, só se sobrar tempo |

**Por que a Etapa 1 vem primeiro:** é a única que não precisa de Azure, de GPU nem de modelos
pesados. Roda só com os dados públicos, então fica pronta e testável antes do resto.

**Por que "extra" é opcional:** o enunciado não pede API nem Docker. A arquitetura em camadas
já deixa o sistema pronto para isso (basta um adaptador novo), então fica para o fim.

## Etapa 1 em detalhe

| Passo | O que faz |
|---|---|
| 1.1 | **Download parcial** dos dados de movimento (`--only`, `--limit-records`, `--full`) |
| 1.2 | **Domínio e portas**: `Measurement`, `Finding`, `Severity`, `Alert` e os contratos |
| 1.3 | **Leitura dos vitais** do MIMIC (FC, SpO2, PA, FR, temperatura), com °F→°C e filtro de valores impossíveis |
| 1.4 | **NEWS2**: regra clínica explicável, linha de base e proxy clínico |
| 1.5 | **Z-score robusto causal**: mediana/MAD numa janela que só olha o passado |
| 1.6 | **Isolation Forest**: anomalias multivariadas, com split por paciente (sem vazamento) |
| 1.7 | **Prescrições**: terapia duplicada, dose fora do padrão, remédio incompatível com o estado |
| 1.8 | **Movimento**: inatividade prolongada e impactos parecidos com queda (acelerômetro) |
| 1.9 | **Evolução**: tendência por paciente (estável, melhorando, piorando) |
| 1.10 | **Alertas**: regra de gravidade, deduplicação e escalada; destinos console e arquivo |
| 1.11 | **Pipeline**: um comando que roda tudo (ler → detectar → alertar → relatório) |
| 1.12 | **Avaliação**: anomalias injetadas, precisão, *recall*, atraso de detecção; logging; docs |

O monitoramento "em tempo real" é feito por **replay**: o pipeline reproduz os dados gravados em
ordem cronológica, e os detectores só enxergam o passado, como fariam num fluxo ao vivo.

## Datasets

| Dataset | Acesso | Uso | Etapa |
|---|---|---|---|
| [MIMIC-IV Clinical Database Demo 2.2](https://physionet.org/content/mimic-iv-demo/) | aberto (ODbL) | vitais (`chartevents`), prescrições, evolução | 1 |
| [Wearable-exercise-frailty](https://physionet.org/content/wearable-exercise-frailty/) | aberto (CC BY-NC-SA 4.0) | acelerômetro: padrões de movimentação | 1 |
| [VOICED](https://registry.opendata.aws/voiced/) | aberto (ODC-By) | validar jitter/shimmer/HNR (saudável × patológico) | 2 |
| [AudioSet](https://research.google.com/audioset/dataset/index.html) | CC BY 4.0 | eventos respiratórios (tosse, chiado, respiração) | 2 |

**Wearable-exercise-frailty tem 2,5 GB** (80 pacientes, 98 registros de acelerômetro). O download
padrão traz só `acc/`, 8 registros (5 pacientes): **103 MB**. Para mais, use `--limit-records N`
(20 registros ≈ 450 MB) ou `--full` (acelerômetro inteiro, 2,2 GB). O servidor entrega o arquivo
`LICENSE.txt` vazio, então ele é ignorado (a licença está no catálogo e na página do dataset).

**MOVERS foi descartado:** é um dataset de respostas emocionais de voluntários saudáveis em
laboratório (PPG, GSR, olhar, expressão facial). Não é clínico, não tem SpO2/pressão/temperatura,
nem áudio ou vídeo, e seu acelerômetro é marcado como não confiável pelos autores.

Os datasets são baixados por script (`python -m medmonitor.interfaces.cli.download_data`), com
SHA-256 verificado, e nunca entram no git.

## Decisões

- **OpenPose → YOLOv8-pose:** o enunciado diz "modelos como". YOLOv8-pose roda em CPU e evita a
  instalação do OpenPose no Windows; a troca será justificada no relatório técnico.
- **Azure como caminho principal**, atrás de portas, com adaptador local apenas para testes.
- **Avaliação sem rótulos clínicos de anomalia:** o MIMIC não os traz. Será feita por anomalias
  injetadas em pacientes de teste, mais um proxy clínico (NEWS2), declarado como limitação.
