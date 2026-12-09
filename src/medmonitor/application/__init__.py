"""Application layer: use cases that orchestrate the domain through ports.

Dependency rule: may import `medmonitor.domain` and `medmonitor.ports`. It never
knows which concrete technology (Azure, YOLO, scikit-learn...) sits behind a port.
"""
