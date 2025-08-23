# sample_ked.py — toio の LED を on/off するサンプル
from toio_controller import ToioController
import time

def demo(ctrl: ToioController):
    time.sleep_ms(120)
    print("--- LED ON (白)")
    ctrl.led_on(r=255, g=255, b=255, ms=2000)
    time.sleep_ms(1000)
    print("--- LED OFF")
    ctrl.led_off()
    time.sleep_ms(1000)
    print("--- LED ON (赤)")
    ctrl.led_on(r=255, g=0, b=0, ms=500)
    time.sleep_ms(1000)
    print("--- LED OFF")
    ctrl.led_off()
    time.sleep_ms(1000)

def run(demo_fn, debug=False):
    ctrl = ToioController(debug=debug)
    if not ctrl.connect_and_discover():
        print("[main] toio に接続できませんでした")
        return
    try:
        demo_fn(ctrl)
    except Exception as e:
        print("[main] exception:", e)
    finally:
        try: ctrl.disconnect()
        except: pass
        print("完了")

if __name__ == "__main__":
    run(demo, debug=False)
