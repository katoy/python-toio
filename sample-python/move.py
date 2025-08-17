import asyncio
from toio.cube import ToioCoreCube

async def main():
    try:
        async with ToioCoreCube() as cube:
            print("go forward")
            await cube.api.motor.motor_control(10, 10)
            await asyncio.sleep(2)
            print("stop")
            await cube.api.motor.motor_control(0, 0)
            print("spin turn (1000[ms])")
            await cube.api.motor.motor_control(50, -50, 1000)
            await asyncio.sleep(2)
            print("end")
    except Exception as e:
        # 例外内容を表示（学習用）
        print("No cubes found or error occurred:", e)


if __name__ == "__main__":
    asyncio.run(main())