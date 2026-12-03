# Plano de testes

Execute:

```powershell
python -m pytest -q
```

Os testes cobrem ângulo reto e raso, contagem de repetições, negação textual, renormalização da fusão, debounce, mobilidade e tendência clínica. Os testes de integração executam os quatro pipelines sobre dados sintéticos.

## Regressão comportamental
Os limiares são parametrizados em módulos `config.py`. Alterar um limiar deve mudar contagem ou latência sobre as anomalias injetadas. Os testes de integração comprovam que eventos aparecem em posições conhecidas, mas não fixam métricas geradas por um modelo externo.

## Ambiente sem chave
Todos os fluxos usam fallback offline quando Azure não está configurado.
