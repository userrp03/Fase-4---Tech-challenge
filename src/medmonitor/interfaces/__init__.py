"""Interfaces: entry points of the system (CLI, HTTP API, dashboard).

Dependency rule: composition root. It is the only layer allowed to import every
other one, wiring adapters into use cases.
"""
