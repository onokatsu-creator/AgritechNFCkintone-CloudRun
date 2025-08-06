# AgritechNFCkintone-replit 開発・デプロイ手順

このプロジェクトをGoogle Cloud Shellで開発し、Cloud Runにデプロイするための手順書です。

---

## 開発環境での動作確認

ソースコード（`main.py` や `templates/` 内のHTMLファイルなど）を編集・修正した内容を、本番環境にデプロイする前に確認するための手順です。

1.  **プロジェクトディレクトリへ移動します。**
    もしCloud Shellのホームディレクトリ（`~`）などにいる場合は、まず以下のコマンドでこのプロジェクトのディレクトリに移動してください。
    ```bash
    cd AgritechNFCkintone-replit
    ```

2.  **開発用サーバーを起動します。**
    以下のコマンドを実行します。これにより、`.env`ファイルから環境変数が読み込まれ、開発用のWebサーバーが起動します。
    ```bash
    ./run_dev.sh
    ```

3.  **Webプレビューで動作を確認します。**
    サーバーが起動したら、Cloud Shellの右上にある「Webプレビュー」アイコンをクリックし、「ポート8080でプレビュー」を選択します。
    新しいブラウザタブでアプリケーションが開かれるので、修正内容が正しく反映されているか確認してください。

4.  **開発サーバーを停止します。**
    確認が終わったら、Cloud Shellのターミナル画面を選択し、キーボードの `Ctrl + C` を押してサーバーを停止してください。

---

## 本番環境へのデプロイ

開発環境で動作確認が完了したソースコードを、公開されている本番URL（Cloud Run）に反映させるための手順です。

1.  **コンテナイメージをビルドします。**
    現在のソースコードを元に、Cloud Runで動作させるためのコンテナイメージをビルド（作成）します。
    ```bash
    gcloud builds submit --tag asia-northeast1-docker.pkg.dev/$(gcloud config get-value project)/cloud-run-source-deploy/agritech-nfc-kintone
    ```

2.  **ビルドしたイメージをデプロイします。**
    新しく作成したコンテナイメージをCloud Runにデプロイします。これにより、公開URLの内容が新しいバージョンに更新されます。
    ```bash
    gcloud run deploy agritech-nfc-kintone \
      --image asia-northeast1-docker.pkg.dev/$(gcloud config get-value project)/cloud-run-source-deploy/agritech-nfc-kintone \
      --region asia-northeast1 \
      --allow-unauthenticated
    ```

---
