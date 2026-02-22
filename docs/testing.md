# テストフレームワーク

QEMUを使用した`app.elf`の自動テストフレームワーク。

## 概要

このテストフレームワークは、QEMUでARM ELFファイルを実行し、UART出力を検証するために設計されています。pytestをベースにしており、拡張性を考慮した構成になっています。

## 前提条件

- Python 3.10以上
- uv (Pythonパッケージマネージャー)
- QEMU (ARM版)
- ビルド済みの`build/app.elf`

## ディレクトリ構成

```
tests/
├── __init__.py
├── conftest.py          # pytest fixtures
├── test_uart.py         # UART出力テスト
├── test_integration.py  # 統合テスト (将来用)
└── qemu/
    ├── __init__.py
    ├── runner.py        # QEMUプロセス管理
    └── uart.py          # UART読み取り・パース
```

## 各ファイルの役割

### `conftest.py`

pytestのfixtureを定義。テスト実行時に自動的にロードされる。

| Fixture | 説明 |
|---------|------|
| `load_env` | `.env`ファイルを読み込み、QEMUパスを設定 (session scope) |
| `project_root` | プロジェクトルートのパス |
| `elf_path` | テスト対象のELFファイルパス |
| `qemu_cmd` | QEMUコマンドのパス |
| `qemu_runner` | QEMURunnerインスタンス (setup/teardown自動化) |
| `uart_reader` | UartReaderインスタンス |

### `qemu/runner.py`

QEMUプロセスの管理を行うクラス。

```python
class QemuRunner:
    def start() -> None          # QEMUを起動
    def stop() -> None           # QEMUを停止
    def get_output() -> str      # 現在の出力を取得
    def read_until(pattern, timeout) -> str  # パターンが出現するまで読み取り
```

**実装のポイント:**
- スレッドを使用してstdoutを継続的にバッファリング
- `select`ではなく専用スレッドでノンブロッキング読み取りを実現
- コンテキストマネージャー対応 (`with`文で使用可能)

### `qemu/uart.py`

UART出力の読み取りと解析を行うクラス。

```python
class UartOutput:
    raw: str              # 生の出力文字列
    lines: list[str]      # 行ごとのリスト
    def contains(pattern) -> bool
    def matches(pattern) -> list[re.Match]
    def get_lines_with(text) -> list[str]

class UartReader:
    def read_all(timeout) -> UartOutput
    def read_until_pattern(pattern, timeout) -> UartOutput
    def wait_for_line(expected, timeout) -> Optional[str]
```

## テストの実行

### 基本的な実行

```bash
# 依存関係のインストール
uv sync

# 全テスト実行
uv run pytest

# 詳細出力
uv run pytest -v

# 特定のテストのみ
uv run pytest tests/test_uart.py::TestUartOutput::test_hello_world_output
```

### QEMUパスの設定

`.env`ファイルで設定:

```
QEMU=/path/to/qemu-system-arm
```

デフォルトは`qemu-system-arm`。

## テストの書き方

### 基本的なテスト

```python
class TestUartOutput:
    def test_hello_world_output(self, uart_reader: UartReader) -> None:
        output = uart_reader.read_all(timeout=5.0)
        assert output.contains("Hello World")
```

### パターンマッチング

```python
def test_pattern_match(self, uart_reader: UartReader) -> None:
    output = uart_reader.read_all(timeout=5.0)
    matches = output.matches(r"Counter: \d+")
    assert len(matches) > 0
```

### 特定の行を待機

```python
def test_wait_for_line(self, uart_reader: UartReader) -> None:
    line = uart_reader.wait_for_line("Ready", timeout=10.0)
    assert line is not None
```

## 拡張性

### GDB接続の追加

`qemu/runner.py`にGDB接続機能を追加可能:

```python
def start_with_gdb(self, port: int = 1234) -> None:
    # -S -gdb tcp::port オプションを追加
    pass
```

### セミホストリングの追加

`qemu/`に新しいモジュールを追加:

```
tests/qemu/
├── runner.py
├── uart.py
└── semihosting.py  # 新規追加
```

### 新しいテストカテゴリ

- `test_integration.py`: 統合テスト
- `test_boot.py`: ブートシーケンステスト
- `test_memory.py`: メモリ操作テスト

## トラブルシューティング

### テストがタイムアウトする

- QEMUのパスが正しいか確認
- ELFファイルがビルドされているか確認
- タイムアウト値を増やす: `timeout=10.0`

### 出力が取得できない

- QEMUが正しく起動しているか確認
- UARTの初期化コードが正しいか確認
- `read_all()`の前に十分な待機時間を設定

### LSPエラーが表示される

```bash
uv sync  # 依存関係を再インストール
```

## 設定

### `pyproject.toml`

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
timeout = 30  # デフォルトのタイムアウト (秒)
```
