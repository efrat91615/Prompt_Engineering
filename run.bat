@echo off
chcp 65001 >nul
uv sync --native-tls
uv run python main.py
pause
