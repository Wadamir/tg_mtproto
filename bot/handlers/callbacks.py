from aiogram import Router

from bot.handlers.admin_callbacks import router as admin_callbacks_router
from bot.handlers.user_callbacks import router as user_callbacks_router


router = Router()
router.include_router(user_callbacks_router)
router.include_router(admin_callbacks_router)
