"""Ports: interfaces (typing.Protocol) that the application needs from the outside world.

Examples: Transcriber, TextAnalyzer, PoseEstimator, AlertSink, EventBus.

Dependency rule: may import only `medmonitor.domain`.
"""
