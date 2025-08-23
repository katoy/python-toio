# toio_connect_active.py — 見つけた瞬間に接続する安定版
import bluetooth, time
from micropython import const

_IRQ_SCAN_RESULT           = const(5)
_IRQ_SCAN_DONE             = const(6)
_IRQ_PERIPHERAL_CONNECT    = const(7)
_IRQ_PERIPHERAL_DISCONNECT = const(8)

SCAN_MS = 8000
INT_US  = 30_000
WIN_US  = 30_000
NAME_KEYWORDS = ("toio", "toio Core Cube")  # 必要なら増やす

def iter_ad(adv):
    i = 0
    while i + 1 < len(adv):
        ln = adv[i]
        if ln == 0:
            break
        t = adv[i + 1]
        yield t, memoryview(adv)[i + 2 : i + 1 + ln]
        i += 1 + ln

def name_from(adv):
    for t, v in iter_ad(adv):
        if t in (0x09, 0x08):  # Complete/Shortened Local Name
            try:
                return bytes(v).decode("utf-8", "ignore")
            except:
                pass
    return ""

class Central:
    def __init__(self):
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.irq(self._irq)
        self.reset()

    def reset(self):
        self.target = None
        self.scan_done = False
        self.connected = False
        self.disconnected = False
        self.conn_handle = None
        self._connecting = False

    def _irq(self, event, data):
        if event == _IRQ_SCAN_RESULT:
            addr_type, addr, adv_type, rssi, adv_data = data
            name = name_from(adv_data)
            if name and any(k in name for k in NAME_KEYWORDS):
                # 見つけたら即スキャン停止→即接続（RPA変化対策）
                try:
                    self.ble.gap_scan(None)
                except OSError:
                    pass
                if not self._connecting and not self.connected:
                    self._connecting = True
                    try:
                        self.ble.gap_connect(addr_type, bytes(addr))
                    except OSError:
                        self._connecting = False

        elif event == _IRQ_SCAN_DONE:
            self.scan_done = True

        elif event == _IRQ_PERIPHERAL_CONNECT:
            conn_handle, addr_type, addr = data
            self.conn_handle = conn_handle
            self.connected = True
            self._connecting = False
            print("接続しました。conn_handle =", self.conn_handle)

        elif event == _IRQ_PERIPHERAL_DISCONNECT:
            conn_handle, addr_type, addr = data
            if self.conn_handle == conn_handle:
                self.conn_handle = None
            self.connected = False
            self.disconnected = True
            self._connecting = False
            print("切断しました。")

    def scan_then_connect(self, timeout_ms=10000, retries=2):
        """見つかった瞬間に接続。失敗時はリトライ"""
        for attempt in range(1, retries + 2):
            self.scan_done = False
            self.disconnected = False
            self.connected = False
            self._connecting = False
            print(f"Scanning… (try {attempt})")
            try:
                self.ble.gap_scan(SCAN_MS, INT_US, WIN_US, True)  # アクティブ
            except TypeError:
                self.ble.gap_scan(SCAN_MS, INT_US, WIN_US)

            t0 = time.ticks_ms()
            while (not self.connected) and time.ticks_diff(time.ticks_ms(), t0) < timeout_ms:
                time.sleep_ms(50)

            try:
                self.ble.gap_scan(None)  # 念のため停止
            except OSError:
                pass

            if self.connected:
                return True

            print("接続タイムアウト（再試行します）")
            time.sleep_ms(400)

        print("接続タイムアウト")
        return False

    def disconnect(self):
        if self.conn_handle is None:
            print("未接続")
            return True
        try:
            self.ble.gap_disconnect(self.conn_handle)
        except OSError as e:
            print("切断要求エラー:", e)
            return False

        t0 = time.ticks_ms()
        while not self.disconnected and time.ticks_diff(time.ticks_ms(), t0) < 2000:
            time.sleep_ms(50)
        return True

if __name__ == "__main__":
    c = Central()
    if c.scan_then_connect():
        time.sleep(2)
        c.disconnect()
