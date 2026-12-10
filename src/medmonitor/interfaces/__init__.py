"""Interfaces: pontos de entrada do sistema (linha de comando, API HTTP, dashboard).

Regra de dependência: é a raiz de composição. É a única camada que pode importar todas as
outras, ligando os adaptadores aos casos de uso.
"""
