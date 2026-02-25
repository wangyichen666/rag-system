"""辅助函数"""
from pathlib import Path


def setup_directories():
    """创建必要的目录"""
    directories = [
        "data/documents",
        "logs",
        "models"
    ]

    for dir_path in directories:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
