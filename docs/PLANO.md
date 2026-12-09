# Plano do projeto

Tech Challenge Fase 4 (FIAP): monitoramento multimodal de pacientes. Cada etapa termina com
revisão antes de seguir para a próxima.

## Requisitos do enunciado × etapas

| Requisito do enunciado | Etapa |
|---|---|
| **3. Detecção de anomalias** (sinais vitais, prescrições, movimentação) + alertas | 1 |
| **2. Análise de áudio** (Azure Speech to Text, Azure Text Analytics, voz) | 2 |
| **1. Análise de vídeo** (pose, YOLOv8, relatório de desvios) | 3 |
| Fusão multimodal e fluxo do alerta à equipe médica | 4 |
| Escalabilidade (API, dashboard, contêineres) | 5 |
| Entregáveis: relatório técnico e vídeo de até 15 min | 6 |

## Etapas

| # | Etapa | Estado |
|---|---|---|
| 0 | **Fundação**: estrutura em camadas, configuração, qualidade, CI, download de dados | concluída |
| 1 | **Anomalias**: vitais (NEWS2, z-robusto causal, Isolation Forest), prescrições, movimento, evolução | pendente |
| 2 | **Áudio**: Azure STT + Language, features vocais, eventos respiratórios (YAMNet) | pendente |
| 3 | **Vídeo**: YOLOv8-pose (postura) e YOLOv8 (zonas), relatório automático | pendente |
| 4 | **Fusão e alertas**: janela por paciente, escalada, deduplicação, destinos | pendente |
| 5 | **API, dashboard e Docker** | pendente |
| 6 | **Relatório técnico e vídeo de demonstração** | pendente |

## Datasets

| Dataset | Acesso | Uso | Etapa |
|---|---|---|---|
| [MIMIC-IV Clinical Database Demo 2.2](https://physionet.org/content/mimic-iv-demo/) | aberto (ODbL) | vitais (`chartevents`), prescrições, evolução | 1 |
| [Wearable-exercise-frailty](https://physionet.org/content/wearable-exercise-frailty/) | aberto (CC BY-NC-SA 4.0) | acelerômetro: padrões de movimentação | 1 |
| [VOICED](https://registry.opendata.aws/voiced/) | aberto (ODC-By) | validar jitter/shimmer/HNR (saudável × patológico) | 2 |
| [AudioSet](https://research.google.com/audioset/dataset/index.html) | CC BY 4.0 | eventos respiratórios (tosse, chiado, respiração) | 2 |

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
