# ARM Cortex-A9 Minimal ELF

ARM Cortex-A9用の最小限のブートローダープロジェクト。

## 前提条件

- ARMクロスコンパイラ: `arm-none-eabi-gcc`
- ARM GDB: `arm-none-eabi-gdb`
- QEMU: `qemu-system-arm` (ARM版)

```bash
brew install arm-none-eabi-gcc arm-none-eabi-gdb
```

## ビルド

```bash
mkdir build && cd build
cmake ..
make
```

生成物: `build/app.elf`

## QEMUで実行

```bash
qemu-system-arm -M xilinx-zynq-a9 -nographic -kernel build/app.elf
```

## GDBでデバッグ

```bash
# ターミナル1: QEMUをGDBサーバーモードで起動
qemu-system-arm -M xilinx-zynq-a9 -nographic -kernel build/app.elf -S -gdb tcp::1234

# ターミナル2: GDB接続
arm-none-eabi-gdb build/app.elf
(gdb) target remote :1234
(gdb) break main
(gdb) continue
```

## VS Codeでデバッグ

1. VS Codeでプロジェクトを開く
2. C/C++拡張機能をインストール
3. F5キーでデバッグ開始

## プロジェクト構成

```
.
├── CMakeLists.txt      # ビルド設定
├── link.ld             # リンカースクリプト
├── src/
│   ├── startup.s       # ベクターテーブル、初期化コード
│   └── main.c          # メイン関数
└── .vscode/
    ├── launch.json     # デバッグ設定
    └── tasks.json      # タスク設定
```

## メモリマップ

| セクション | アドレス | サイズ |
|-----------|---------|--------|
| .text     | 0x00100000 | ~148 bytes |
| .bss      | 0x00100094 | 4 bytes |
| スタック   | 0x00110098 | 64KB |

## ブートシーケンス

1. `_start` - ベクターテーブル (0x00100000)
2. `_reset` - スタック初期化、BSSクリア
3. `main` - ユーザーコード
