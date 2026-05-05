# 軽量PLMのインストールと使い方

このドキュメントは、ユーザーが LightPLM Project で軽量PLMを使うための手順です。軽量PLMは、Codex で開発するときに、要求、設計、実装、テスト、検証証跡のつながりを残すための小さな管理仕組みです。

## 何ができるか

軽量PLMを使うと、次のことを Project 内で確認できます。

- どの要求に対して作業したか。
- その要求に対応する設計、実装、テスト、検証証跡があるか。
- 作業完了前に、抜け漏れがないか。
- 後から見たときに、なぜその変更をしたか。

ユーザーが毎回すべてのIDや文書を手で管理する必要はありません。通常は自然文で Codex に依頼し、Codex が既存要求を特定するか、新しい要求IDを作成します。

## インストール

### 既にこの Project に入っている場合

この Project には軽量PLMが導入済みです。まず Project ルートで次を実行して、使える状態か確認します。

```powershell
python tools/plm_status.py
python tools/plm_validate.py
python tools/plm_report.py
```

成功すると、次のような結果になります。

```text
PLM validation passed: graph, documents, and required trace links are consistent.
Wrote plm\reports\traceability.md
```

HTMLレポートも `plm/reports/index.html` に生成されます。

### 別の Project に導入する場合

LightPLMリポジトリからインストーラを実行します。

```powershell
python install_lightplm.py C:\path\to\your-project
```

事前確認だけしたい場合は `--dry-run` を付けます。

```powershell
python install_lightplm.py C:\path\to\your-project --dry-run
```

スターター ZIP を使う場合は、ZIPを展開したフォルダから同じコマンドを実行します。

Codexに導入を依頼する場合は、次のように伝えます。

```text
添付した codex_lightweight_plm_starter.zip をもとに、この Project で軽量PLMを利用できるようにしてください。
導入後に python tools/plm_validate.py と python tools/plm_report.py を実行してください。
```

Codex は、`plm/`、`tools/`、`.agents/skills/lightweight-plm/`、`.codex/hooks/`、`AGENTS.md`、`README.md` などを追加または更新します。

## 最初に見る場所

- `README.md`: 概要と基本コマンド。
- `docs/lightweight-plm-usage.md`: この使い方ガイド。
- `AGENTS.md`: Codex が守る軽量PLMルール。
- `plm/plm.graph.json`: 要求、設計、実装、テスト、検証証跡の対応表。
- `plm/reports/traceability.md`: 自動生成されるトレーサビリティ表。

必要に応じて見る場所は次です。

- `plm/requirements/`: 要求文書。
- `plm/design/`: 設計文書。
- `plm/implementation/`: 実装単位の記録。
- `plm/tests/`: テスト設計と実行コマンド。
- `plm/verification/`: 検証結果と証跡。
- `plm/decisions/`: 設計判断、仕様判断、例外判断。

## 開発を依頼する

ユーザーは、まず自然文でやりたいことを伝えれば十分です。

```text
軽量PLM手順に従って、部品表を登録できるようにしてください。
完了前に python tools/plm_validate.py と python tools/plm_report.py を実行してください。
```

既存の要求IDが分かっている場合だけ、次のようにIDを指定します。

```text
軽量PLM手順に従って、REQ-0001 の使い方ドキュメントを更新してください。
```

要求IDが分からない場合は、指定しなくて構いません。Codex が次のどちらかを行います。

- 既存要求に当てはまる場合: その要求IDを作業対象にする。
- 既存要求に当てはまらない場合: 新しい `REQ-xxxx` を作成する。

## 要求IDについて

要求IDは、作業を後から追跡するための番号です。例: `REQ-0001`。

ユーザーが要求IDを決める必要があるのは、主に次の場合です。

- すでに存在する特定の要求に対して作業してほしい。
- レビューや会話で「今回はこの要求だけ」と明示したい。
- 複数の要求候補があり、どれに紐づけるかユーザー判断が必要。

それ以外の場合は、Codex に「軽量PLM手順に従って」と依頼すれば、Codex が要求IDを特定または作成します。

## 作業中に確認されること

要望が曖昧な場合、Codex は実装前に確認します。

```text
要件は以下の理解で合っていますか？
...
```

この確認が出た場合は、内容が合っていれば「OK」や「その理解で進めてください」と返します。違う場合は、修正点を自然文で伝えます。

## 完了時に見ること

作業完了時は、Codex の最終報告で次を確認します。

- 対象要求ID。
- 対応する設計ID、実装ID、テストID、検証ID。
- 変更したファイル。
- 実行した検証コマンド。
- 残課題。

Project ルートで次を実行すると、軽量PLMの整合性を自分でも確認できます。

```powershell
python tools/plm_status.py
python tools/plm_validate.py
python tools/plm_report.py
```

生成された `plm/reports/traceability.md` には、要求ごとの対応表が出ます。
ブラウザで見たい場合は、`plm/reports/index.html` を開きます。

## Codexに任せてよいこと

通常、次は Codex に任せて構いません。

- 新しい `REQ-xxxx`、`DSN-xxxx`、`IMP-xxxx`、`TST-xxxx`、`VER-xxxx` の作成。
- `plm/plm.graph.json` の更新。
- 実装ファイル一覧の更新。
- テスト結果や検証証跡の追記。
- `python tools/plm_validate.py` の実行。
- `python tools/plm_report.py` の実行。
- `python tools/plm_from_diff.py` による変更ファイルのPLM記録漏れ確認。

ユーザーが主に行うことは、やりたいことを伝えること、Codex の要件理解が正しいか確認すること、完了報告を見ることです。

## 完了条件

軽量PLM上では、作業は次を満たすまで完了ではありません。

- 対象要求に受け入れ基準がある。
- 対象要求に設計リンクがある。
- 対象要求に実装リンクがある。
- 対象要求にテストリンクがある。
- テストコマンドまたは検証方法が文書化されている。
- 検証結果が `plm/verification/` に記録されている。
- `python tools/plm_validate.py` が成功する。

## 例外の扱い

調査や文書化だけで実装ファイルがない場合でも、理由を `plm/decisions/` または対象の実装記録に残します。ユーザーが細かく指定しなくても、Codex が必要に応じて記録します。

## Stop hook

`.codex/config.toml` には、Codex の Stop hook から `.codex/hooks/plm_stop_gate.py` を呼ぶ設定があります。作業完了時に軽量PLM検証が失敗すると、要求、設計、実装、テスト、検証証跡の不足を解消するまで完了扱いにしません。

この Project では hook パスを Project の絶対パスで設定しています。Project を別の場所へ移動した場合は、`.codex/config.toml` の hook コマンドも更新してください。

## コマンド一覧

| コマンド | 目的 |
|---|---|
| `python tools/plm_status.py` | 現在の要求数、リンク状態、診断、次の行動を1画面で確認する。 |
| `python tools/plm_new.py "<要求タイトル>"` | 新しい `REQ/DSN/IMP/TST/VER` のひな形をまとめて作る。 |
| `python tools/plm_validate.py` | `plm/plm.graph.json` と参照先ファイルの整合性を確認する。 |
| `python tools/plm_report.py` | Markdown と HTML のトレーサビリティレポートを生成する。 |
| `python tools/plm_from_diff.py` | 変更ファイルがPLM台帳に記録されているか確認する。 |
| `python tools/plm_acceptance_test.py` | LightPLMツール自体の妥当性テストを実行する。 |
