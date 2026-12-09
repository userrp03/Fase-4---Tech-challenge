# Configuração do Azure

O projeto usa dois serviços do Azure AI. **Apenas a chave não basta**: cada serviço precisa de
um segundo valor. São 4 variáveis no total, e todas ficam em **um único lugar: o arquivo `.env`**
na raiz do projeto.

| Serviço | Para quê | Variáveis |
|---|---|---|
| **Azure AI Speech** | transcrever o áudio das consultas (speech-to-text) | `AZURE_SPEECH_KEY` + `AZURE_SPEECH_REGION` |
| **Azure AI Language** | sentimento, entidades e frases-chave do texto | `AZURE_LANGUAGE_KEY` + `AZURE_LANGUAGE_ENDPOINT` |

## 1. Criar os recursos (quando tiver a assinatura)

1. No [portal do Azure](https://portal.azure.com): **Criar um recurso** → procure **Speech** → criar.
2. Escolha a região (ex.: *Brazil South*) e o tipo de preço **Free F0**, se disponível.
   Confirme os limites atuais do tier gratuito no próprio portal.
3. Repita para **Language**.

> Alternativa: um único recurso **Azure AI services** (multisserviço) dá uma chave que serve
> para os dois. Nesse caso, copie a mesma chave nas duas seções.

## 2. Onde achar cada valor

No recurso criado, abra **Chaves e Ponto de Extremidade** (*Keys and Endpoint*):

| Variável | O que copiar |
|---|---|
| `AZURE_SPEECH_KEY` / `AZURE_LANGUAGE_KEY` | **CHAVE 1** (ou CHAVE 2) |
| `AZURE_SPEECH_REGION` | **Local/Região**, em minúsculas e sem espaço: `brazilsouth` |
| `AZURE_LANGUAGE_ENDPOINT` | **Ponto de Extremidade**: `https://<nome>.cognitiveservices.azure.com` |

## 3. Onde colocar

```powershell
copy .env.example .env        # só na primeira vez
```

Abra o `.env` e preencha:

```ini
AZURE_SPEECH_KEY=cole-a-chave-aqui
AZURE_SPEECH_REGION=brazilsouth
AZURE_LANGUAGE_KEY=cole-a-chave-aqui
AZURE_LANGUAGE_ENDPOINT=https://seu-recurso.cognitiveservices.azure.com
```

O `.env` está no `.gitignore` e **nunca deve ser commitado**. Se uma chave vazar, gere uma nova
no portal (botão *Regenerar chave*).

## 4. Verificar

```powershell
python -m medmonitor.interfaces.cli.check_azure
```

| Saída | Significado |
|---|---|
| `[ OK ]` | chave aceita pelo serviço |
| `[ -- ]` | variáveis ainda não preenchidas |
| `[FAIL]` | chave, região ou endpoint incorretos (a mensagem diz qual) |

Código de saída: `0` tudo OK · `1` alguma falha · `2` algo não configurado.

## Como o código usa esses valores

Nenhum módulo lê variáveis de ambiente diretamente. Tudo passa por
`medmonitor.config.settings.Settings`, que valida os valores (região normalizada, endpoint
obrigatoriamente `https://`) e protege as chaves (`SecretStr`: não aparecem em `repr` nem em logs).
Os adaptadores da Etapa 2 pedirão as credenciais com `settings.require_azure_speech()` e
`settings.require_azure_language()`, que falham com uma mensagem indicando exatamente qual
variável falta. **Nada além do `.env` precisará ser configurado.**
