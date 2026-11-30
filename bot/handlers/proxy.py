from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, BufferedInputFile
from bot.services.proxy import ProxyService

# Defining the router locally
router = Router()

@router.message(Command("proxy"))
async def handle_proxy_command(message: Message, proxy_service: ProxyService):
    """
    Handles the /proxy command. 
    Delegates link construction and QR generation to ProxyService.
    """
    link = proxy_service.generate_proxy_link()
    qr_buffer = proxy_service.generate_qr_code_buffer(link)
    
    input_file = BufferedInputFile(
        qr_buffer.getvalue(), 
        filename="proxy_qr.png"
    )
    
    await message.reply_document(
        document=input_file,
        caption=(
            f"<b>Your MTProto Proxy Server</b>\n\n"
            f"🔗 <a href='{link}'>Connect to Proxy</a>\n\n"
            f"<code>{link}</code>"
        )
    )
