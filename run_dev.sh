#!/bin/bash
set -a
source .env
set +a
python3 main.py
```    *   **【スクリプトの説明】**
    *   `source .env`: `.env` ファイルを読み込み、書かれている内容を環境変数として設定します。
    *   `python3 main.py`: 環境変数が設定された状態で、開発サーバーを起動します。