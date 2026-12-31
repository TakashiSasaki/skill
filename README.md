# Codex 用のカスタムスキル

`codex/custom` は独立したブランチです。各スキルを直下のディレクトリに収めています。

| スキル | できること | 人向けの資料 |
|---|---|---|
| [conversation-triage](conversation-triage/SKILL.md) | 会話の本文と作業記録から、再開したい問い、次の作業、アーカイブ候補を整理します。履歴は変更しません。 | [使い方・設計の理由・実験報告](conversation-triage/docs/README.md) |
| [conversation-archive](conversation-archive/SKILL.md) | 許可された会話の保管・復元を自分で実行するか、別のエージェントに依頼し、内容と影響範囲を照合します。 | [自然言語の依頼例](conversation-archive/references/delegation.ja.md)・[実験結果と判断の理由](conversation-archive/references/experience.ja.md) |

分類結果の A は整理候補です。アーカイブする依頼があるときだけ実行段階に進みます。対象の ID と操作が明確なら、実行スキル単独でも利用できます。

使いたいスキルのディレクトリを丸ごと取得してください。手順から参照するスクリプトや資料も含まれます。
