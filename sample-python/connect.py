import asyncio
from toio.cube import ToioCoreCube

async def main():
    try:
        # 1台目のキューブをスキャンして接続
        cube = ToioCoreCube()
        await cube.scan()
        await cube.connect()
        print("Connected")

        print("  sleep 1 ...")
        await asyncio.sleep(1)
        await cube.disconnect()
        print("Disconnected")
    except Exception as e:
        # 例外内容を表示（学習用）
        print("No cubes found or error occurred:", e)


if __name__ == "__main__":
    asyncio.run(main())