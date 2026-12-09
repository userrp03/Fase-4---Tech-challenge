"""Adapters: concrete implementations of ports (Azure, YOLO, scikit-learn, storage...).

Dependency rule: may import `medmonitor.domain`, `medmonitor.ports` and
`medmonitor.config`. Swapping a technology means writing a new adapter, nothing else.
"""
