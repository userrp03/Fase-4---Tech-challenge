# Relatório Técnico

## 11.1 Descrição do fluxo multimodal

```mermaid
flowchart TB
  G[Gerador sintético determinístico] --> D[Data loader]
  D --> V[Vídeo]
  D --> A[Áudio]
  D --> X[Texto clínico]
  D --> S[Sinais vitais]
  D --> P[Prescrição]
  D --> M[Movimentação]
  V --> F[Fusão tardia]
  A --> F
  X --> E[Debounce e alertas]
  S --> E
  P --> E
  M --> E
  E --> F
  F --> R[Relatórios]
```

A fusão é tardia porque sinais possuem janela, taxa e natureza diferentes. O peso efetivo é `peso_base × confiança`, depois normalizado pela soma dos pesos efetivos das modalidades presentes. Quando uma modalidade falta, seus pesos não participam e ela é listada em `ausentes`. A latência é medida entre o início da janela do gabarito e o primeiro alerta correspondente.

## 11.2 Modelos e técnicas aplicadas por tipo de dado

### Vídeo
- Técnica: keypoints pré-calculados, cinemática por amplitude/assimetria e regras clínicas.
- Parâmetros: baseline nos primeiros 35%, três episódios consecutivos, amplitude < 60 ou queda de 20%, assimetria > baseline + 18.
- Escolha: permite demonstração local sem treinamento.
- Limitações: não mede pose real nem validação hospitalar.
- Alternativa descartada: treinamento de modelo de visão, que exigiria dataset privado e custo maior.

### Áudio
- Técnica: estimadores locais de f0, jitter, shimmer, HNR, articulação e pausa; Azure opcional.
- Parâmetros: transcrição local em texto, cache por SHA-256 e hipótese heurística ponderada.
- Escolha: execução sem credenciais e fallback explícito.
- Limitações: estimadores simples não equivalem instrumentos clínicos.
- Alternativa descartada: Azure obrigatório, incompatível com execução offline.

### Texto
- Técnica: vocabulário controlado, detecção de negação em quatro tokens e comparação lexical.
- Limitações: sem contexto semântico profundo.
- Alternativa descartada: modelo externo de classificação não necessário no dataset sintético.

### Sinais vitais
- Técnica: z robusto por paciente com mediana/MAD, Isolation Forest e pisos de segurança.
- Parâmetros: treino do Isolation Forest apenas nos primeiros 35%; piso z 3,5; semente 4010.
- Escolha: o baseline é individual e o z evita contaminação por anomalia. O Isolation Forest só usa calibração inicial para evitar vazamento do holdout.
- Limitações: dados sintéticos e poucas observações.
- Alternativa descartada: z global e média/desvio, porque evento contaminaria a própria baseline.

### Prescrição
- Técnica: regras determinísticas para salto de dose, alta vigilância, interação e suspensão.
- Limitações: lista farmacológica reduzida.
- Alternativa descartada: inferência probabilística não explicável neste protótipo.

### Movimentação
- Técnica: baseline individual de passos, tempo fora do leito e velocidade.
- Limitações: sem validação de queda real.
- Alternativa descartada: baseline global, por esconder perfis individuais.

### Fusão
- Técnica: média ponderada por confiança com renormalização.
- Escolha: fusão tardia preserva independência das modalidades.

## 11.3 Resultados obtidos

Execução real registrada em `reports/anomaly_detection/alerts_summary.json`:

|Métrica|Valor obtido|Critério|Status|
|---|---:|---:|---|
|Precisão|0,0690|máx. FP 10% não convertido diretamente|não atendido pela forma atual|
|Recall|0,6667|≥0,80|não atendido nesta execução|
|F1|0,1250|não definido|medido|
|Latência média|5,00 min|≤20 min|atendido|
|Latência máxima|10,00 min|não definido|medida|

O recall não foi elevado artificialmente. A contagem do relatório é 29 alertas, com 4 alertas de mobilidade, 1 texto de deterioração, 9 deteriorações vitais, 9 interações, 1 alta vigilância, 1 salto, 1 suspensão e 2 evoluções textuais. Níveis: 18 ALERTA, 3 ATENCAO, 6 CRITICO e 2 INFO.

Comparação executada:

|Gabarito|Tipo|Status observado|
|---|---|---|
|paciente_01 02:00–03:00|deterioracao_vital|detectado às 02:00–03:00|
|paciente_02 04:00–07:00|deterioracao_mobilidade|detectado em mobilidade/alertas, fora da contagem da janela de avaliação do motor de sinais|
|paciente_01 00:00:20–01:00|queda_amplitude|evento de vídeo às 00:00:22|

Tempo real observado no orquestrador completo: 1,6438 segundos em execução local desta sessão. Tempos por modalidade não foram separados em artefato próprio nesta versão; os tempos disponíveis são: anomalia 1,6233 s e orquestrador completo 1,6438 s.

## 11.4 Exemplos reais

1. Vídeo — paciente_01, 2026-01-01T00:00:22+00:00, `queda_amplitude`, nível ATENCAO. Evidência: amplitude caiu de baseline 74,1 para 48,4.
2. Sinais vitais — paciente_01, 2026-01-01T02:00:00+00:00, `deterioracao_vital`, nível CRITICO. Evidência: desvio robusto máximo por paciente 86,98.
3. Áudio — paciente_01, arquivo fadiga, hipótese `disartria/fadiga_vocal`, score 1,0, provedor offline(cache). Evidência do snapshot: shimmer 0,452 e termos afirmados de falta de ar.
4. Prescrição — paciente_01, 2026-01-01T03:00:00+00:00, `salto_dose`, nível ALERTA. Evidência: metoprolol 25 para 75 mg.
5. Mobilidade — paciente_02, queda de deambulação em relatório de mobilidade, modalidade mobilidade.

## 11.5 Limitações e trabalhos futuros

Os dados são sintéticos e não representam validação clínica. Pose e áudio dependem de qualidade do ambiente. Não existe concorrência multi-leito. Uso real exigiria broker, armazenamento auditável, LGPD, revisão humana, validação clínica prospectiva e certificação correspondente.

## 11.6 Referências

- PhysioNet
- AudioSet
- Azure Cognitive Services — documentação de Speech to Text e Text Analytics
- MediaPipe
- YOLOv8 / Ultralytics
- scikit-learn, Isolation Forest
