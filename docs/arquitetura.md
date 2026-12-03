# Arquitetura

## Fluxo

```mermaid
flowchart LR
  G[Gerador sintético] --> I[Ingestão]
  I --> V[Vídeo]
  I --> A[Áudio]
  I --> S[Sinais vitais]
  I --> P[Prescrição]
  I --> M[Movimentação]
  I --> T[Texto clínico]
  V --> F[Fusão tardia]
  A --> F
  S --> D[Debounce]
  P --> D
  M --> D
  T --> D
  D --> F
  F --> R[JSON e Markdown]
```

A fusão é tardia porque as modalidades têm taxas incompatíveis e podem falhar independentemente. O peso efetivo é `peso_base * confiança`, renormalizado pela soma dos pesos efetivos presentes. Modalidades ausentes são listadas e não recebem contribuição.

A latência é medida como diferença entre o timestamp da janela detectada e o início da janela correspondente no gabarito.

## Segurança e privacidade
Nenhum texto de paciente é enviado ao logger. `.env` e `.cache` são ignorados pelo Git. Dados sensíveis são mantidos localmente no dataset sintético.
