# toio_controller.py — UUID探索ベースの toio コントローラ（MicroPython NimBLE）
# 機能: 接続/探索・Motor・Sound(効果音/メロディ/ブロッキング)・LED(点灯/パターン)
#       Battery(Read)・Button(通知/Read)・任意Notify購読
# 依存: MicroPython bluetooth モジュール（ESP32 NimBLE）

import bluetooth
import time
from micropython import const

# ==== IRQ codes ====
_IRQ_SCAN_RESULT                 = const(5)
_IRQ_SCAN_COMPLETE               = const(6)
_IRQ_PERIPHERAL_CONNECT          = const(7)
_IRQ_PERIPHERAL_DISCONNECT       = const(8)
_IRQ_GATTC_SERVICE_RESULT        = const(9)
_IRQ_GATTC_SERVICE_DONE          = const(10)
_IRQ_GATTC_CHARACTERISTIC_RESULT = const(11)
_IRQ_GATTC_CHARACTERISTIC_DONE   = const(12)
_IRQ_GATTC_READ_RESULT           = const(15)
_IRQ_GATTC_NOTIFY                = const(18)

# ==== toio UUID（前方一致キー；小文字で比較）====
SVC_KEY     = "10b20100"
ID_KEY      = "10b20101"
MOTOR_KEY   = "10b20102"
LIGHT_KEY   = "10b20103"   # ← LED
SOUND_KEY   = "10b20104"
SENSOR_KEY  = "10b20106"
BUTTON_KEY  = "10b20107"
BATTERY_KEY = "10b20108"
CONF_KEY    = "10b201ff"

# ==== Button 値 ====
BTN_RELEASED = 0x00
BTN_PRESSED  = 0x80

def _clamp(v, lo, hi): return lo if v < lo else hi if v > hi else v

def _iter_ad(adv):
    i = 0
    L = len(adv)
    mv = memoryview(adv)
    while i + 1 < L:
        ln = adv[i]
        if ln == 0: break
        t = adv[i + 1]
        yield t, mv[i + 2 : i + 1 + ln]
        i += 1 + ln

def _name_from(adv):
    for t, v in _iter_ad(adv):
        if t in (0x09, 0x08):  # Complete/Shortened Local Name
            try: return bytes(v).decode("utf-8", "ignore")
            except: pass
    return ""

class ToioController:
    def __init__(self, debug=False):
        self.debug = debug
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.irq(self._irq)

        # 状態
        self.conn_handle = None
        self._scan_done = False
        self._target = None
        self._connected = False
        self._disconnected = False

        # GATT列挙バッファ
        self._services = []   # (start, end, uuid_str)
        self._chars    = []   # (def_h, val_h, props, uuid_str)
        self._svc_done = False
        self._chr_done = False
        self._svc_range = None

        # value handle 一覧
        self.h = {
            "id": None, "motor": None, "light": None, "sound": None,
            "sensor": None, "button": None, "battery": None, "conf": None
        }

        # READ/NOTIFY
        self._last_read = {}      # handle -> bytes
        self._notify_cb = {}      # handle -> callable

    # ---------- IRQ ----------
    def _irq(self, event, data):
        if event == _IRQ_SCAN_RESULT:
            addr_type, addr, adv_type, rssi, adv_data = data
            name = _name_from(adv_data)
            if name and ("toio" in name.lower()):
                self._target = (addr_type, bytes(addr))
        elif event == _IRQ_SCAN_COMPLETE:
            self._scan_done = True

        elif event == _IRQ_PERIPHERAL_CONNECT:
            conn_handle, addr_type, addr = data
            self.conn_handle = conn_handle
            self._connected = True
            if self.debug: print("接続しました。conn_handle =", self.conn_handle)

        elif event == _IRQ_PERIPHERAL_DISCONNECT:
            conn_handle, addr_type, addr = data
            if self.conn_handle == conn_handle:
                self.conn_handle = None
            self._disconnected = True
            if self.debug: print("切断しました。")

        elif event == _IRQ_GATTC_SERVICE_RESULT:
            ch, start, end, uuid = data
            if (self.conn_handle is not None) and (ch == self.conn_handle):
                self._services.append((start, end, str(uuid).lower()))
        elif event == _IRQ_GATTC_SERVICE_DONE:
            self._svc_done = True

        elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
            ch, def_h, val_h, props, uuid = data
            if (self.conn_handle is not None) and (ch == self.conn_handle):
                self._chars.append((def_h, val_h, props, str(uuid).lower()))
        elif event == _IRQ_GATTC_CHARACTERISTIC_DONE:
            self._chr_done = True

        elif event == _IRQ_GATTC_READ_RESULT:
            ch, value_handle, val = data
            if (self.conn_handle is not None) and (ch == self.conn_handle):
                self._last_read[value_handle] = bytes(val)

        elif event == _IRQ_GATTC_NOTIFY:
            ch, value_handle, notify_data = data
            if (self.conn_handle is not None) and (ch == self.conn_handle):
                cb = self._notify_cb.get(value_handle)
                if cb:
                    try: cb(bytes(notify_data))
                    except: pass

    # ---------- スキャン→接続→探索 ----------
    def connect_and_discover(self, scan_ms=8000, int_us=30000, win_us=30000, retries=2, timeout_ms=15000):
        for attempt in range(max(1, retries)):
            if self._do_connect(scan_ms, int_us, win_us, timeout_ms):
                if self._discover_all(timeout_ms=timeout_ms):
                    return True
                try: self.disconnect()
                except: pass
                time.sleep_ms(500 + 300 * attempt)
        return False

    def _do_connect(self, scan_ms, int_us, win_us, timeout_ms):
        self._scan_done = False; self._target = None
        self._connected = False; self._disconnected = False
        if self.debug: print("Scanning…")
        try: self.ble.gap_scan(scan_ms, int_us, win_us, True)
        except TypeError: self.ble.gap_scan(scan_ms, int_us, win_us)

        t0 = time.ticks_ms()
        while (not self._scan_done) and time.ticks_diff(time.ticks_ms(), t0) < scan_ms + 1500:
            time.sleep_ms(50)
        try: self.ble.gap_scan(None)
        except OSError: pass

        if not self._target:
            if self.debug: print("toio が見つかりませんでした。")
            return False

        addr_type, addr = self._target
        try: self.ble.gap_connect(addr_type, addr)
        except OSError as e:
            if self.debug: print("接続開始エラー:", e)
            return False

        t1 = time.ticks_ms()
        while (not self._connected) and time.ticks_diff(time.ticks_ms(), t1) < timeout_ms:
            time.sleep_ms(50)
        return self._connected

    def _discover_all(self, timeout_ms=15000):
        if self.conn_handle is None: return False

        # Services
        self._services.clear(); self._svc_done = False; self._svc_range = None
        try: self.ble.gattc_discover_services(self.conn_handle)
        except OSError: pass
        t0 = time.ticks_ms()
        while (not self._svc_done) and time.ticks_diff(time.ticks_ms(), t0) < timeout_ms:
            time.sleep_ms(20)
        for (s, e, u) in self._services:
            if SVC_KEY in u: self._svc_range = (s, e); break
        if self._svc_range is None: self._svc_range = (0x0001, 0xFFFF)

        # Characteristics
        self._chars.clear(); self._chr_done = False
        s, e = self._svc_range
        time.sleep_ms(180)
        try: self.ble.gattc_discover_characteristics(self.conn_handle, s, e)
        except OSError:
            time.sleep_ms(150)
            self.ble.gattc_discover_characteristics(self.conn_handle, s, e)
        t1 = time.ticks_ms()
        while (not self._chr_done) and time.ticks_diff(time.ticks_ms(), t1) < timeout_ms:
            time.sleep_ms(20)

        # マッピング（value handle）
        self.h = {k: None for k in self.h}
        for (_dh, vh, p, u) in self._chars:
            if   ID_KEY      in u: self.h["id"]      = vh
            elif MOTOR_KEY   in u: self.h["motor"]   = vh
            elif LIGHT_KEY   in u: self.h["light"]   = vh
            elif SOUND_KEY   in u: self.h["sound"]   = vh
            elif SENSOR_KEY  in u: self.h["sensor"]  = vh
            elif BUTTON_KEY  in u: self.h["button"]  = vh
            elif BATTERY_KEY in u: self.h["battery"] = vh
            elif CONF_KEY    in u: self.h["conf"]    = vh

        if self.debug:
            print("== Services (%d) ==" % len(self._services))
            for (ss, ee, uu) in self._services:
                print("  %04x-%04x  %s" % (ss, ee, uu))
            print("== Chars (%d) ==" % len(self._chars))
            for (dh, vh, p, uu) in self._chars:
                print("  def=%04x val=%04x props=0x%02x  %s" % (dh, vh, p, uu))
            print("[handles]", self.h)

        return (self.h["motor"] is not None) and (self.h["conf"] is not None)

    # ---------- 接続管理 ----------
    def disconnect(self):
        if self.conn_handle is None: return True
        try: self.ble.gap_disconnect(self.conn_handle)
        except OSError: pass
        t0 = time.ticks_ms()
        while (not self._disconnected) and time.ticks_diff(time.ticks_ms(), t0) < 2000:
            time.sleep_ms(50)
        return True

    # ---------- RW ヘルパ ----------
    def _wr_norsp(self, handle, data, tries=2, delay_ms=20):
        if (handle is None) or (self.conn_handle is None): return False
        last = None
        for _ in range(max(1, tries)):
            try:
                self.ble.gattc_write(self.conn_handle, handle, data, 1)  # NoRsp
                if delay_ms: time.sleep_ms(delay_ms)
                return True
            except OSError as e:
                last = e
                if delay_ms: time.sleep_ms(delay_ms)
        if self.debug and last: print("[wr_norsp] OSError:", last)
        return False

    def _wr_rsp(self, handle, data, delay_ms=30):
        if (handle is None) or (self.conn_handle is None): return False
        try:
            self.ble.gattc_write(self.conn_handle, handle, data, 0)  # With response
            if delay_ms: time.sleep_ms(delay_ms)
            return True
        except OSError as e:
            if self.debug: print("[wr_rsp] OSError:", e)
            return False

    def _read(self, handle, timeout_ms=1200):
        if (handle is None) or (self.conn_handle is None): return None
        self._last_read.pop(handle, None)
        try: self.ble.gattc_read(self.conn_handle, handle)
        except OSError as e:
            if self.debug: print("[read] OSError:", e)
            return None
        t0 = time.ticks_ms()
        while (handle not in self._last_read) and time.ticks_diff(time.ticks_ms(), t0) < timeout_ms:
            time.sleep_ms(10)
        return self._last_read.get(handle)

    def _enable_notify(self, value_handle):
        if value_handle is None: return False
        cccd = value_handle + 1
        return self._wr_rsp(cccd, b"\x01\x00")  # notify enable

    # ---------- Motor ----------
    def stop(self):
        vh = self.h["motor"]
        if vh is None: return False
        pkt = bytes([0x01, 0x01, 0x01, 0, 0x02, 0x01, 0])  # Ctrl=0x01 継続モード0
        return self._wr_norsp(vh, pkt)

    def drive_duration(self, l_dir, l_spd, r_dir, r_spd, ms):
        vh = self.h["motor"]
        if vh is None: return False
        dur = _clamp(ms // 10, 0, 255)
        pkt = bytes([0x02, 0x01, l_dir & 0xFF, _clamp(l_spd, 0, 255),
                     0x02, r_dir & 0xFF, _clamp(r_spd, 0, 255), dur])
        return self._wr_norsp(vh, pkt)

    def forward(self, ms=800, speed=80):  return self.drive_duration(0x01, speed, 0x01, speed, ms)
    def back(self, ms=800, speed=80):     return self.drive_duration(0x02, speed, 0x02, speed, ms)
    def left_spin(self, ms=600, speed=70):  return self.drive_duration(0x02, speed, 0x01, speed, ms)
    def right_spin(self, ms=600, speed=70): return self.drive_duration(0x01, speed, 0x02, speed, ms)

    # ---------- LED (Indicator) ----------
    def led_on(self, ms=0, r=0, g=0, b=0):
        """
        0x03: 点灯（duration=10ms単位, 0=無限）
        1-op: [0x03][duration][ops=0x01][r_id=0x01][r g b]
        """
        vh = self.h["light"]
        if vh is None: return False
        dur = _clamp(ms//10, 0, 255)
        pkt = bytes([0x03, dur, 0x01, 0x01, _clamp(r,0,255), _clamp(g,0,255), _clamp(b,0,255)])
        return self._wr_rsp(vh, pkt)

    def led_blink(self, seq, repeat=0):
        """
        0x04: パターン（最大29op）
        seq: [(ms, r,g,b), ...]  msは10ms単位(1..255)に丸め、repeat: 0=無限
        """
        vh = self.h["light"]
        if vh is None or not seq: return False
        ops = min(len(seq), 29)
        pkt = bytearray([0x04, _clamp(repeat,0,255), ops])
        for (ms, r, g, b) in seq[:ops]:
            pkt += bytes([_clamp(ms//10,1,255), 0x01, 0x01,
                          _clamp(r,0,255), _clamp(g,0,255), _clamp(b,0,255)])
        return self._wr_rsp(vh, bytes(pkt))

    # ---------- Sound ----------
    def sound_stop(self):
        vh = self.h["sound"]
        if vh is None: return False
        return self._wr_rsp(vh, b"\x01")  # stop

    def sound_effect(self, effect_id=4, volume=0xFF):
        vh = self.h["sound"]
        if vh is None: return False
        eid = _clamp(effect_id, 0, 255)
        vol = 0 if volume == 0 else 0xFF
        return self._wr_rsp(vh, bytes([0x02, eid, vol]))

    def sound_melody(self, notes, repeat=1):
        """
        0x03: メロディ
        notes: [(dur_ms, midi, vol), ...] または [(midi, dur_ms)]（vol=255補完）
        非同期再生
        """
        vh = self.h["sound"]
        if (vh is None) or (not notes): return False

        # 取りこぼし防止に一旦 stop
        self._wr_rsp(vh, b"\x01")
        time.sleep_ms(50)

        ops = min(len(notes), 59)
        pkt = bytearray([0x03, _clamp(repeat,0,255), ops])
        for item in notes[:ops]:
            if len(item) == 3:
                dur, midi, vol = item
            else:
                midi, dur = item
                vol = 255
            pkt += bytes([_clamp(dur//10,1,255), _clamp(midi,0,128), _clamp(vol,0,255)])

        if self._wr_rsp(vh, bytes(pkt), delay_ms=40): return True
        return self._wr_norsp(vh, bytes(pkt), tries=2, delay_ms=40)

    def sound_melody_blocking(self, notes, repeat=1, margin_ms=150):
        # 正規化 & 総時間
        norm = []; total = 0
        for item in notes:
            if len(item) == 3:
                dur, midi, vol = item
            else:
                midi, dur = item
                vol = 255
            dur = _clamp(int(dur), 10, 2550)
            midi = _clamp(int(midi), 0, 128)
            vol = _clamp(int(vol), 0, 255)
            norm.append((dur, midi, vol)); total += dur
        if not norm: return False
        if not self.sound_melody(norm, repeat=repeat): return False
        time.sleep_ms(total * max(1, repeat) + margin_ms)
        return True

    # ---------- Battery ----------
    def _battery_from_raw(self, raw: bytes):
        if not raw: return None
        if len(raw) >= 2 and raw[0] == 0x01: return int(raw[1])
        return int(raw[0])

    def read_battery(self):
        vh = self.h["battery"]
        if vh is None: return None
        raw = self._read(vh)
        return self._battery_from_raw(raw)

    # ---------- Button ----------
    def _button_state_from_raw(self, raw: bytes) -> int:
        if not raw: return BTN_RELEASED
        if len(raw) >= 2 and raw[0] == 0x01: return raw[1]
        return raw[-1]

    def enable_button_notify(self, callback=None, debounce_ms=30, only_on_change=True, suppress_initial_released=True):
        vh = self.h["button"]
        if vh is None: return False

        if callback:
            last = {"v": None, "t": 0}
            seen_press = {"ok": (not suppress_initial_released)}
            def _cb(raw: bytes):
                v = self._button_state_from_raw(raw)
                now = time.ticks_ms()
                if not seen_press["ok"] and v == BTN_RELEASED: return
                if v == BTN_PRESSED: seen_press["ok"] = True
                if only_on_change and last["v"] == v: return
                if time.ticks_diff(now, last["t"]) < debounce_ms: return
                last["v"], last["t"] = v, now
                try:
                    try: callback(v)     # int
                    except TypeError: callback(raw)  # 後方互換（bytes）
                except Exception: pass
            self._notify_cb[vh] = _cb

        return self._enable_notify(vh)

    def read_button(self):
        vh = self.h["button"]
        if vh is None: return None
        raw = self._read(vh)
        if raw is None: return None
        v = self._button_state_from_raw(raw)
        return bytes([v])

    # ---------- 任意の通知をRAWで受けたい場合 ----------
    def on_notify(self, key, callback_bytes):
        vh = self.h.get(key)
        if vh is None: return False
        self._notify_cb[vh] = callback_bytes
        return self._enable_notify(vh)
