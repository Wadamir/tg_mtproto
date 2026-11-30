import io
import qrcode

class ProxyService:
    def __init__(self, server_ip: str, port: int, secret: str):
        self.server_ip = server_ip
        self.port = port
        self.secret = secret

    def generate_proxy_link(self) -> str:
        """Constructs a native Telegram MTProto proxy link."""
        return f"tg://proxy?server={self.server_ip}&port={self.port}&secret={self.secret}"

    def generate_qr_code_buffer(self, data: str) -> io.BytesIO:
        """Generates a QR code image in memory as a BytesIO stream."""
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(data)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        return buffer
