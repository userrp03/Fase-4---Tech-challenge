# Monitorização Contínua Multimodal

Protótipo acadêmico local para análise sintética de vídeo, áudio, sinais vitais, prescrições, movimentação e evolução clínica. Não realiza validação clínica nem substitui decisão médica.

## Fora de escopo
Não há interface web, API HTTP, autenticação, banco de dados, Docker, mensageria, Kafka, RabbitMQ, MQTT, WebSocket, OCR, assinatura digital ou integração com prontuário. Em produção seriam necessárias fila/broker, persistência auditável e revisão humana.

## Instalação
```powershell
py -3.14 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
```

## Execução
1. Gere o dataset sintético:
```powershell
python -m src.data_generation.sample_data
```
2. Execute os testes:
```powershell
python -m pytest -q
```
3. Execute módulos isolados:
```powershell
python -m src.pipeline.video_pipeline
python -m src.pipeline.audio_pipeline
python -m src.pipeline.anomaly_pipeline
```
4. Execute o orquestrador completo:
```powershell
python -m src.pipeline.full_pipeline
```
5. Gere a EDA:
```powershell
jupyter nbconvert --execute --to notebook --inplace notebooks/eda_multimodal.ipynb
```

## Azure
O Azure é opcional. Sem variáveis em `.env`, o sistema usa transcrição local e cache offline. A chave nunca é registrada em texto de log ou relatório.

## Tempo real
“Tempo real” significa simulação janela a janela sobre dados históricos. Produção exigiria broker/filas; debounce, escalada e latência já são modelados.

## Estrutura de dados
Consulte `data` após a geração. Os CSV possuem campos `timestamp`, `paciente` e atributos específicos da modalidade. Padrões reais podem substituir os arquivos mantendo nomes de coluna compatíveis.

## Evolução
- Nova modalidade: implementar contrato comum, peso em `fusion_engine.py` e coleta no orquestrador.
- Novo detector: retornar o contrato comum e incluí-lo no pipeline de anomalias.
- Limiares: alterar somente o `config.py` correspondente.
