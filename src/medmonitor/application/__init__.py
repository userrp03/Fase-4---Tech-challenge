"""Camada de aplicação: casos de uso que orquestram o domínio por meio das portas.

Regra de dependência: pode importar ``medmonitor.domain`` e ``medmonitor.ports``. Ela nunca
sabe qual tecnologia concreta (Azure, YOLO, scikit-learn...) está atrás de uma porta.
"""
