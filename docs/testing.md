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
├── test_cmd_server.py   # コマンドサーバーテスト (snapshot使用)
├── test_snapshot.py     # QEMU snapshot機能テスト
└── qemu/
    ├── __init__.py
    ├── runner.py        # QEMUプロセス管理
    ├── uart.py          # UART読み取り・パース
    ├── cmd_client.py    # コマンドクライアント
    └── snapshot_client.py  # QEMU QMP snapshotクライアント
```

## 各ファイルの役割

### `conftest.py`

pytestのfixtureを定義。テスト実行時に自動的にロードされる。

#### 基本Fixtures

| Fixture | Scope | 説明 |
|---------|-------|------|
| `load_env` | session | `.env`ファイルを読み込み、QEMUパスを設定 |
| `project_root` | session | プロジェクトルートのパス |
| `elf_path` | session | テスト対象のELFファイルパス |
| `qemu_cmd` | session | QEMUコマンドのパス |
| `qemu_img` | session | qemu-imgコマンドのパス |
| `qemu_runner` | function | QEMURunnerインスタンス (snapshot無効) |
| `uart_reader` | function | UartReaderインスタンス |
| `cmd_client` | function | CmdClientインスタンス |
| `snapshot_client` | function | SnapshotClientインスタンス |

#### Snapshot最適化Fixtures (高速テスト用)

| Fixture | Scope | 説明 |
|---------|-------|------|
| `qemu_for_cmd_tests` | session | snapshot有効のQEMU (1回だけ起動) |
| `snapshot_client_for_cmd` | session | 初期snapshot保存済みのSnapshotClient |
| `cmd_client_fast` | session | 高速テスト用CmdClient |
| `reset_cmd_state` | function | autouse: 各テスト前にsnapshotをrestore |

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

### `qemu/snapshot_client.py`

QEMU Monitor Protocol (QMP) 経由でsnapshotを操作するクラス。

```python
class SnapshotClient:
    def save_snapshot(tag) -> bool      # snapshotを保存
    def load_snapshot(tag) -> bool      # snapshotを復元
    def delete_snapshot(tag) -> bool    # snapshotを削除
    def list_snapshots() -> list[SnapshotInfo]  # snapshot一覧
    def pause_execution() -> bool       # VMを一時停止
    def continue_execution() -> bool    # VMを再開
```

### `qemu/cmd_client.py`

UART経由でコマンドを送信するクライアント。

```python
class CmdClient:
    def connect() -> None               # 接続
    def disconnect() -> None            # 切断
    def send_command(cmd) -> str        # コマンド送信 & レスポンス取得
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

## Snapshotを使用した高速テスト

QEMUのsnapshot機能を使用すると、テスト間でQEMUを再起動せずに状態をリセットできます。

### 仕組み

1. session scopeでQEMUを1回だけ起動
2. 起動直後に初期状態のsnapshotを保存
3. 各テスト前にsnapshotをrestoreして状態をリセット
4. テスト実行時間を約60-70%短縮

### 使用方法

`cmd_client_fast` fixtureを使用するだけで自動的にsnapshot restoreが適用されます:

```python
class TestEchoCommand:
    def test_echo_returns_same_text(self, cmd_client_fast: CmdClient) -> None:
        response = cmd_client_fast.send_command("ECHO hello")
        assert response == "hello"
```

### パフォーマンス比較

| 項目 | 従来 (cmd_client) | 高速版 (cmd_client_fast) |
|------|-------------------|--------------------------|
| QEMU起動回数 | テスト数分 | 1回 |
| 12テストの実行時間 | 約12-15秒 | 約3.5秒 |
| 短縮率 | - | 60-70% |

### 注意点

- `cmd_client_fast`はsession scopeのため、テスト間で接続が維持される
- 各テスト前に`reset_cmd_state` fixtureが自動的にsnapshotをrestore
- テスト内で永続的な変更を行う場合、他のテストに影響しないようsnapshot restoreを確認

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

- `test_cmd_server.py`: コマンドサーバーテスト (snapshot使用推奨)
- `test_snapshot.py`: QEMU snapshot機能テスト
- `test_uart.py`: UART出力テスト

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
