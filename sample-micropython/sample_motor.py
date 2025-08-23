# main.py — toio_controller を使った最小デモ（run_safe不要版）
from toio_controller import ToioController
import time

def demo(ctrl: ToioController):
    # 開始直後はREPLが落ち着かないことがあるので少し待つ
    time.sleep_ms(120)
    
    print("--- 前進 0.5秒")
    ctrl.forward(ms=500, speed=50)
    time.sleep_ms(1000)

    print("--- 右回転 0.5秒")
    ctrl.right_spin(ms=500, speed=80)
    time.sleep_ms(1000)

    print("--- 後退 0.8秒")
    ctrl.back(ms=800, speed=50)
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
        try: ctrl.stop()
        except: pass
        try: ctrl.disconnect()
        except: pass
        print("完了")

if __name__ == "__main__":
    run(demo, debug=False)

