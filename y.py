# toio_test_motor_bleak_fix.py
import asyncio
from bleak import BleakScanner, BleakClient

UUID_MOTOR  = "10b20102-5b3b-4571-9508-cf3efcd7bbae"
UUID_LIGHT  = "10b20103-5b3b-4571-9508-cf3efcd7bbae"

def motor_start_forward(ls=200, rs=200):
    # 0x01: 継続なし（停止を送るまで回る）
    return bytes([0x01, 0x01, 0x01, ls & 0xFF,  0x02, 0x01, rs & 0xFF])

def motor_stop():
    return bytes([0x01, 0x01, 0x01, 0,  0x02, 0x01, 0])

def motor_forward_timed(ls=200, rs=200, ms=1000):
    # 0x02: 時間指定（末尾1バイト=10ms単位, 1..255）
    dur = max(1, min(255, ms // 10))
    return bytes([0x02, 0x01, 0x01, ls & 0xFF,  0x02, 0x01, rs & 0xFF, dur])

async def main():
    print("Scanning…")
    devs = await BleakScanner.discover(timeout=5)
    dev = next((d for d in devs if (d.name or "").lower().startswith("toio")), None)
    if not dev:
        print("toio が見つかりません"); return
    print("Found:", dev.address, dev.name)

    async with BleakClient(dev) as client:
        print("Connected.")
        motor = light = None
        for s in client.services:
            for ch in s.characteristics:
                if ch.uuid.lower() == UUID_MOTOR:
                    motor = ch
                elif ch.uuid.lower() == UUID_LIGHT:
                    light = ch

        # Light: write (応答あり)
        if light:
            print("Light 青1秒（response=True）")
            await client.write_gatt_char(light, bytes([0x03,0x01,0x01, 0x00,0x00,0xFF, 0xE8,0x03]), response=True)

        # Motor: write-without-response（応答なしのみ！）
        if motor:
            print("Motor 連続前進→停止（response=False）")
            await client.write_gatt_char(motor, motor_start_forward(200,200), response=False)
            await asyncio.sleep(1.0)
            await client.write_gatt_char(motor, motor_stop(), response=False)

            print("Motor 1秒前進（response=False）")
            await client.write_gatt_char(motor, motor_forward_timed(200,200,1000), response=False)
            await asyncio.sleep(1.3)

if __name__ == "__main__":
    asyncio.run(main())
