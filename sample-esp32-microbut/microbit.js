// 受信（ESP32→micro:bit）を表示（デバッグ用）
bluetooth.onUartDataReceived("\n", function () {
    s = bluetooth.uartReadUntil("\n")
    control.inBackground(function () {
        // LED状態同期（画面右下）
        if (s == "STATE:ON") {
            led.plot(4, 4);
        } else if (s == "STATE:OFF") {
            led.unplot(4, 4);
        }
    });
})
// 接続/切断の可視化と初回メッセージ
bluetooth.onBluetoothConnected(function () {
    ready = true
    basic.showIcon(IconNames.Yes)
    bluetooth.uartWriteString("BOOT\n")
})
bluetooth.onBluetoothDisconnected(function () {
    ready = false
    basic.showIcon(IconNames.No)
})
// A/B で送信（接続済みのときだけ）
input.onButtonPressed(Button.A, function () {
    if (ready) {
        bluetooth.uartWriteString("LED,ON\n")
        basic.showString("A")
    }
})
input.onButtonPressed(Button.AB, function () {
    if (ready) {
        bluetooth.uartWriteString("LED,TOGGLE\n")
        basic.showString("AB")
    }
})
input.onButtonPressed(Button.B, function () {
    if (ready) {
        bluetooth.uartWriteString("LED,OFF\n")
        basic.showString("B")
    }
})
let ready = false
let s = ""
// ★必須：UARTサービス開始
bluetooth.startUartService()
// 電源ONサイン
basic.showIcon(IconNames.Heart)
