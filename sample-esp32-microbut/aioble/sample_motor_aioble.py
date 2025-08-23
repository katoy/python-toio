# sample_motor_aioble.py — aioble版 toio モーター制御サンプル
# 依存: toio_controller_aioble.py, aioble, uasyncio, bluetooth


import uasyncio as asyncio
from toio_controller_aioble import ToioControllerAioble

def motor_packet(left_speed, right_speed, duration_ms):
    """toioモーター制御パケット生成（前進/停止）"""
    duration = max(0, min(duration_ms // 10, 255))
    return bytes([0x02, 0x01, 0x01, left_speed, 0x02, 0x01, right_speed, duration])

def stop_packet():
    """toioモーター停止パケット生成"""
    return bytes([0x01, 0x01, 0x01, 0, 0x02, 0x01, 0])

async def main():
    ctrl = ToioControllerAioble(debug=True)
    print("スキャン＆接続中…")
    if not await ctrl.scan_and_connect(scan_ms=30000):
        print("toioが見つかりませんでした")
        return
    print("サービス探索中…")
    await ctrl.discover_services()
    print("モーター制御: 前進→停止")
    # 前進（1秒間、速度80）
    await ctrl.write_motor(motor_packet(80, 80, 1000))
    await asyncio.sleep(1.2)
    # 停止
    await ctrl.write_motor(stop_packet())
    print("停止しました")
    await ctrl.disconnect()
    print("切断完了")

if __name__ == "__main__":
    asyncio.run(main())
