# Arquitetura

Arquitetura **hexagonal (ports & adapters)** em **monolito modular**: as fronteiras entre módulos
já são as de serviços independentes, então separar em serviços depois não exige reescrever a lógica.

## Camadas e regra de dependência

```
        interfaces ──► application ──► ports ◄── adapters
            │               │            │           │
            └───────────────┴────► domain ◄──────────┘
                              config  (lido por adapters e interfaces)
```

| Camada | Responsabilidade | Pode importar |
|---|---|---|
| `domain` | Entidades e regras do problema (`Finding`, `Alert`, risco) | só a biblioteca padrão |
| `ports` | Contratos (`typing.Protocol`) que a aplicação exige do mundo externo | `domain` |
| `application` | Casos de uso que orquestram o domínio através das portas | `domain`, `ports` |
| `adapters` | Implementações concretas: Azure, YOLO, scikit-learn, armazenamento | `domain`, `ports`, `config` |
| `interfaces` | Pontos de entrada: CLI, API HTTP, dashboard (raiz de composição) | todas |
| `config` | Configuração tipada via ambiente (12-factor) | nada |

**Por que isso escala:** trocar Azure por outro provedor, ou o barramento em memória por Service Bus,
é escrever **um adaptador novo**. Nenhum caso de uso muda.

**A regra é verificada, não apenas combinada:** `tests/unit/test_architecture.py` lê os imports de
cada módulo e falha se uma camada importar outra que não deveria (ou se o `domain` importar qualquer
biblioteca de terceiros). Isso foi comprovado introduzindo uma violação de propósito: o teste a pegou.

## Fluxo-alvo (evolução)

```
 fontes ──► barramento ──► workers por modalidade ──► findings ──► fusão ──► alertas ──► destinos
                           (vídeo · áudio · vitais ·                (janela     (dedupe,    (console,
                            prescrição · movimento)                  por         escalada)   webhook, API)
                                                                     paciente)
```

Hoje o barramento será em memória. Cada worker é uma função pura sobre uma porta, então levá-lo
para Azure Service Bus/Kafka, com escala horizontal por modalidade, só exige um adaptador de barramento.

## Convenções

- **Código** em inglês e ASCII; **documentação** em português.
- **Configuração** nunca é lida no import; sempre via `get_settings()`.
- **Segredos** em `SecretStr`; o logger mascara campos sensíveis automaticamente.
- **Dados e modelos** nunca vão para o git (`data/`, `models/`); são baixados por script, com SHA-256 verificado.
- **Testes** isolados do ambiente real (`tests/conftest.py` limpa variáveis e não lê o `.env` do desenvolvedor).
