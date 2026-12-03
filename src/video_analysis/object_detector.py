"""Detecção opcional de objetos por YOLOv8."""
from __future__ import annotations


def detectar_zona(caminho_video: str, modelo: str = "") -> dict:
    try:
        from ultralytics import YOLO
    except Exception:
        return {"provider": "offline", "deteccoes": [], "aviso": "ultralytics não instalado; cinemática mantida"}
    try:
        return {"provider": "yolo", "deteccoes": YOLO(modelo or "yolov8n.pt") if modelo else []}
    except Exception as erro:
        return {"provider": "offline", "deteccoes": [], "aviso": str(erro)}
