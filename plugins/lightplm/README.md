# LightPLM Codex Plugin

This plugin packages the LightPLM workflow skill for Codex users.

The plugin is intended to be distributed with the LightPLM repository and used
alongside the root `tools/`, `.codex/`, `.agents/`, and `plm/` files.

Default workflow prompt:

```text
LightPLM手順に従って、この開発要望を要求・設計・実装・テスト・検証証跡まで整理してください。
完了前に python tools/plm_status.py と python tools/plm_validate.py を実行してください。
```
