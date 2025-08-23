# microbit_controller_aioble.py
# micro:bit BLE制御用クラス（aiobleベース）
import aioble
import utime

class MicrobitControllerAioble:
    def __init__(self, device):
        self.device = device
        self.conn = None
        self.rx_char = None
        self.tx_char = None

    async def connect(self, timeout_ms=6000):
        self.conn = await self.device.connect(timeout_ms=timeout_ms)
        return self.conn

    async def exchange_mtu(self):
        try:
            await self.conn.exchange_mtu()
        except Exception:
            pass

    async def discover_chars(self, uuid_nus, uuid_rx, uuid_tx):
        svc = await self.conn.service(uuid_nus)
        self.rx_char = await svc.characteristic(uuid_rx)
        self.tx_char = await svc.characteristic(uuid_tx)
        return self.rx_char, self.tx_char

    async def subscribe_rx(self):
        await self.rx_char.subscribe(indicate=True)

    async def send_keepalive(self, keepalive_ms):
        # 省略: 必要に応じて実装
        pass

    async def disconnect(self):
        if self.conn:
            await self.conn.disconnect()
            self.conn = None

    async def send_state(self, msg):
        if self.tx_char:
            await self.tx_char.write(msg)

    async def recv_loop(self, rx_callback):
        # 省略: 必要に応じて実装
        pass
