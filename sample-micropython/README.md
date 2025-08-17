# toio MicroPython サンプルプログラム

このディレクトリには、toioコアキューブをMicroPythonで制御するためのサンプルプログラムが含まれています。

## 動作環境

- **ハードウェア:** ESP32を搭載した開発ボード
- **ファームウェア:** MicroPython
- **BLEスタック:** `nimble` パッケージが必要です。`upip` などでインストールしてください。

```bash
import upip
upip.install("micropython-nimble")
```

## ファイル構成

- `toio_controller.py`
  - toioコアキューブをBLEで制御するためのメインライブラリです。
  - 機能：モーター制御、LEDの点灯・点滅、サウンド再生（効果音・メロディ）、バッテリー残量取得、ボタン状態の読み取り・通知
- `toio_connect_active.py`
  - toioコアキューブにアクティブスキャン方式で接続するサンプルです。
  - `toio_controller.py`よりも安定した接続が可能です。
- `sample_motor.py`
  - `toio_controller.py`ライブラリを使用して、toioのモーター（前進、後退、回転）を制御する基本的なサンプルです。
- `sample_sounds.py`
  - `toio_controller.py`ライブラリを使用して、サウンド、LED、ボタン機能を確認するためのサンプルです。

## 使い方

各`*.py`ファイルをMicroPythonが動作するデバイス（ESP32など）に転送し、実行してください。

**例：`sample_motor.py` を実行する場合**

```python
import sample_motor
sample_motor.run(sample_motor.demo)
```

各ファイルの `if __name__ == "__main__":` ブロック内を参考に、対話的に実行することも可能です。