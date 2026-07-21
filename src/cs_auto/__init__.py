"""客服小精灵 Web 自动化测试框架。"""

from .config import Settings, load_settings
from .models import AutomationCase

__all__ = ["AutomationCase", "Settings", "load_settings"]
