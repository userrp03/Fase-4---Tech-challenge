# medmonitor: monitoramento multimodal de pacientes

Tech Challenge da Fase 4 (FIAP Pós Tech, IADT): analisar **vídeo, áudio e dados clínicos** para
identificar sinais precoces de risco e alertar a equipe médica, usando Azure AI, YOLOv8 e detecção
de anomalias.

> Projeto acadêmico. Não é dispositivo médico e não substitui decisão clínica.

**Estado atual:** Etapa 0 (fundação) concluída; Etapa 1 (anomalias e alertas) em andamento.
Veja o [plano](docs/PLANO.md).

## Pré-requisitos

- Python **3.12**
- Git

## Instalação

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1          # se o PowerShell bloquear scripts, use .venv\Scripts\python direto
python -m pip install -e ".[dev]"
copy .env.example .env
```

## Configurar o Azure (quando tiver os recursos)

Preencha no `.env` as 4 variáveis `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION`,
`AZURE_LANGUAGE_KEY` e `AZURE_LANGUAGE_ENDPOINT`, e verifique:

```powershell
python -m medmonitor.interfaces.cli.check_azure
```

Passo a passo completo, com o local de cada valor no portal: [docs/azure.md](docs/azure.md).

## Baixar os dados

```powershell
python -m medmonitor.interfaces.cli.download_data --list
python -m medmonitor.interfaces.cli.download_data mimic-iv-demo
python -m medmonitor.interfaces.cli.download_data wearable-exercise-frailty
```

Os arquivos vão para `data/raw/<dataset>` (ignorado pelo git) com SHA-256 verificado.
Reexecutar só baixa o que falta.

O `wearable-exercise-frailty` completo tem 2,5 GB, então o padrão baixa só um subconjunto
(8 registros do acelerômetro, 103 MB). Para mudar: `--limit-records N`, `--only acc/` ou `--full`.

## Qualidade

```powershell
python -m ruff check .            # lint
python -m ruff format --check .   # formatação
python -m mypy                    # tipos (modo strict)
python -m pytest                  # testes + cobertura
```

O mesmo roda no CI a cada push (`.github/workflows/ci.yml`).
Para rodar o lint automaticamente antes de cada commit: `pip install pre-commit && pre-commit install`.

## Estrutura

```
src/medmonitor/
  domain/        entidades do problema (Python puro)
  ports/         contratos que a aplicação exige do exterior
  application/   casos de uso
  adapters/      Azure, YOLO, scikit-learn, datasets, armazenamento
  interfaces/    CLI, API e dashboard
  config/        configuração tipada e logging
tests/           testes unitários
docs/            plano, arquitetura e guia do Azure
```

Detalhes e regras de dependência entre camadas: [docs/arquitetura.md](docs/arquitetura.md).

## Convenção de commits

[Conventional Commits](https://www.conventionalcommits.org/) em português, um commit por responsabilidade:

```
tipo(escopo): resumo no imperativo, até ~70 caracteres

Corpo opcional explicando o quê e, principalmente, o porquê.
```

Tipos usados: `feat`, `fix`, `refactor`, `test`, `docs`, `build`, `ci`, `chore`.
