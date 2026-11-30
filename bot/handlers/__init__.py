"""
Telegram handlers layer.

Contains message, command and callback handlers.
Handlers should be thin and delegate logic to services.
"""

from bot.handlers import proxy as proxy_router

__all__ = ["proxy_router"]
