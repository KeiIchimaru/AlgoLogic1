# AlgoLogic1

このプロジェクトは、note記事「アルゴロジック１ チャレンジ問題 ４９全部の解答・全部見つけたい」と連動し、アルゴロジック１のチャレンジ問題の解答を作成・検証するための基盤です。

現在は、問題ごとの解答を実行する共通仮想マシン `AlgoLogic1VM` を実装しています。各問題に対応する派生クラス（`VM01` など）を追加していく構成です。全49問の解答や自動探索機能がすべて実装済みという意味ではありません。

## 主な機能

- ボード、ロボットの位置・向き、旗の状態を管理
- 前進・左右移動・方向転換、複合コマンド、ネストしたループを実行
- ボード外への移動を判定し、すべての旗を取得したかを検証
- 使用可能コマンドと引数、およびコマンド列の構成・順序を検証

## 使用例

`AlgoLogic1VM` は直接インスタンス化せず、問題ごとの派生クラスから使用します。ボードでは `＃` が空白セル、`！` が旗、`０`〜`７` がロボットの位置と初期方向、全角スペース `　` がボード外を表します。

```python
from algologic1 import AlgoLogic1Constant as C
from algologic1 import AlgoLogic1VM


class VM01(AlgoLogic1VM):
    pass


board = (
    "＃＃＃＃＃",
    "＃＃！＃＃",
    "＃＃０＃＃",
    "＃＃＃＃＃",
    "＃＃＃＃＃",
)

vm = VM01(board, ((C.CMD_FORWARD, 1),))
cleared = vm.execute(((C.CMD_FORWARD, 1),))
print(cleared)  # True
```

`execute()` は、全ての旗を取得できた場合に `True` を返します。移動がボード外に及んだ場合は `False` を返します。

## セットアップとテスト

Python 3.15 以上を使用してください。

```bash
uv sync
uv run python -m unittest discover -s tests -v
```

## ドキュメント

- [詳細設計書](docs/詳細設計書.md)
- [テスト仕様書](docs/テスト仕様書.md)