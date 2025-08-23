# sample_led_aioble.py — aioble版 toio LED制御サンプル

import uasyncio as asyncio
from toio_controller_aioble import ToioControllerAioble

async def led_blink_sequence(ctrl, times=2, color=(255,255,255), on_time=1.2, off_time=0.5):
    """toio LEDを指定回数点灯・消灯するシーケンス"""
    r, g, b = color
    for _ in range(times):
        print("LED ON（白）")
        await ctrl.led_on(r=r, g=g, b=b)
        await asyncio.sleep(on_time)
        print("LED OFF")
        await ctrl.led_on(ms=0, r=0, g=0, b=0)
        await asyncio.sleep(off_time)

async def main():
    ctrl = ToioControllerAioble(debug=True)
    print("スキャン＆接続中…")
    if not await ctrl.scan_and_connect(scan_ms=30000):
        print("toioが見つかりませんでした")
        return
    print("サービス探索中…")
    await ctrl.discover_services()
    await led_blink_sequence(ctrl)
    await ctrl.disconnect()
    print("切断完了")

if __name__ == "__main__":
    asyncio.run(main())
