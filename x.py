# toio_dump_handles_bleak.py  (PC側: ThonnyのローカルPythonで実行)
# 1) 近くの toio を探す → 2) 接続して全サービス/特性を列挙 → 3) toioのUUIDを抽出して value handle を表示
import asyncio
from bleak import BleakScanner, BleakClient

TOIO_NAME_KEYS = ("toio", "toio Core Cube")  # 必要なら変更

UUID_MOTOR  = "10b20102-5b3b-4571-9508-cf3efcd7bbae"
UUID_LIGHT  = "10b20103-5b3b-4571-9508-cf3efcd7bbae"
UUID_BUTTON = "10b20107-5b3b-4571-9508-cf3efcd7bbae"

def is_toio(d):
    n = (d.name or "").lower()
    return any(k in n for k in TOIO_NAME_KEYS)

async def main():
    print("Scanning…")
    devices = await BleakScanner.discover(timeout=5.0)
    targets = [d for d in devices if is_toio(d)]
    if not targets:
        print("toio が見つかりません。スマホの toio アプリを終了/BT OFF にして、toio を再起動して再試行してください。")
        for d in devices:
            print(f"- {d.address}  {d.name}")
        return
    dev = targets[0]
    print(f"Found toio: {dev.address}  {dev.name}")

    async with BleakClient(dev) as client:
        print("Connected.")
        handles = {}
        for svc in client.services:
            for ch in svc.characteristics:
                u = ch.uuid.lower()
                if u in (UUID_MOTOR, UUID_LIGHT, UUID_BUTTON):
                    handles[u] = ch.handle
        print("=== toio handles ===")
        for k, v in handles.items():
            print(k, "=>", hex(v), v)

        if UUID_LIGHT in handles:
            print("\nLight に青1秒コマンドを書いてテストします…")
            cmd = bytes([0x03,0x01,0x01, 0x00,0x00,0xFF, 0xE8,0x03])
            await client.write_gatt_char(handles[UUID_LIGHT], cmd, response=True)
            print("OK")

if __name__ == "__main__":
    asyncio.run(main())
