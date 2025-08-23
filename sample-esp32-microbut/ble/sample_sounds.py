# main_sound_light_button.py
from toio_controller import ToioController
import time

def run():
    c = ToioController(debug=False)
    if not c.connect_and_discover():
        print("connect failed"); return
    try:
        print("Battery:", c.read_battery(), "%")

        # Sound
        print("--- play sound")
        c.sound_effect(4); time.sleep_ms(300)
        c.sound_melody_blocking([(300,60,255),(300,62,255),(300,64,255)], repeat=2)

        # LED
        print("--- LED on, blink")
        c.led_on(300, 255,0,0)
        c.led_blink([(300,255,0,0),(300,0,0,255)], repeat=3)

        # Button
        def on_btn(v:int):
            print("Button:", "PRESSED" if v==0x80 else "RELEASED")
        c.enable_button_notify(on_btn, debounce_ms=30, only_on_change=True, suppress_initial_released=True)

        print("--- Waiting 5s… press/release")
        t0 = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), t0) < 5000:
            time.sleep_ms(50)
    finally:
        try: c.stop()
        except: pass
        try: c.disconnect()
        except: pass
        print("完了")

if __name__ == "__main__":
    run()
