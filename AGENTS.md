# Repository Instructions

<!-- LIGHTPLM:AGENTS:START -->
## Lightweight PLM Rules

このリポジトリでは、Codex は軽量 PLM 手順に従う。

Codex は、機能追加、仕様変更、バグ修正、テスト追加を行う前に、次を確認すること。

1. 対象要求 ID を特定する。要求 ID がない場合は、`plm/requirements/` に要求文書を作り、`plm/plm.graph.json` に `requirement` item を追加する。
2. 要求に対応する設計 ID、実装 ID、テスト ID、検証 ID を `plm/plm.graph.json` で確認する。
3. 対応関係がない場合は、作業前または作業中に追加する。
4. 実装後、関連する Markdown 文書と `plm/plm.graph.json` を更新する。
5. 完了前に `python tools/plm_status.py` と `python tools/plm_validate.py` を実行する。
6. 最終報告では、要求 ID、設計 ID、実装箇所、テスト ID、検証結果、残課題を明記する。

## Definition of Done

作業は次を満たすまで完了ではない。

- 対象要求に受け入れ基準がある。
- 対象要求に設計リンクがある。
- 対象要求に実装リンクがある。ただし純粋な調査・文書化タスクでは不要とし、理由を Decision Log に記録する。
- 対象要求にテストリンクがある。
- テストコマンドまたは検証方法が文書化されている。
- `python tools/plm_validate.py` が成功する。

## Priority Files

- `plm/plm.graph.json`: 要求・設計・実装・テスト・検証の機械可読インデックス。
- `plm/requirements/`: 要求文書。
- `plm/design/`: 設計文書。
- `plm/tests/`: テスト設計文書。
- `plm/verification/`: 検証証跡。
- `plm/decisions/`: 設計判断、仕様判断、例外判断。
- `tools/plm_status.py`: 状態、診断、次の行動の確認。
- `tools/plm_validate.py`: PLM 整合性チェック。
- `tools/plm_report.py`: Markdown/HTML レポート生成。
- `.agents/skills/lightweight-plm/SKILL.md`: 再利用可能な軽量 PLM 作業手順。

仕様・設計・テストの対応を曖昧なまま実装だけを進めてはならない。対応関係を仮定した場合、その仮定を Markdown 文書または Decision Log に記録すること。
<!-- LIGHTPLM:AGENTS:END -->
