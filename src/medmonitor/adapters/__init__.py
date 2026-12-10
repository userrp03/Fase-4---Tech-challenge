"""Adaptadores: implementações concretas das portas (Azure, YOLO, scikit-learn, armazenamento...).

Regra de dependência: pode importar ``medmonitor.domain``, ``medmonitor.ports`` e
``medmonitor.config``. Trocar uma tecnologia é escrever um adaptador novo, e só isso.
"""
