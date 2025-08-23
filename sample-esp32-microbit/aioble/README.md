# ESP32 + toio + micro:bit BLE制御サンプル

このリポジトリは、ESP32（MicroPython）を使って toio™ および micro:bit を BLE（Bluetooth Low Energy）で制御するサンプルコード集です。

## 構成ファイル
- `reciver_aioble.py` : ESP32で toio と micro:bit を同時制御するメインスクリプト
- `sample_led_aioble.py` : toio のLED制御サンプル
- `sample_motor_aioble.py` : toio のモーター制御サンプル
- `toio_controller_aioble.py` : toio BLE制御クラス
- `microbit_controller_aioble.py` : micro:bit BLE制御クラス

## 主な機能
- ESP32の物理ボタンで toio のLEDや micro:bit の状態を制御
- toio のLED点灯・消灯、モーター前進・停止
- micro:bit への状態通知（UART経由）
- BLEデバイスの自動再接続・スキャン

## 実行方法
1. MicroPythonファームウェアをESP32に書き込む
2. 必要なファイルをESP32に転送
3. `reciver_aioble.py` などを実行

## 注意事項
- BLE通信には aioble ライブラリが必要です
- ESP32のファームウェアは最新版を推奨します
- toio™/micro:bit の電源・ペアリング状態を確認してください

## ライセンス
MIT License

---
ご質問・要望は Issue へどうぞ。
