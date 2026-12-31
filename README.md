# 会話を整理する2つのスキル

考えかけの相談を探したいときは、まず会話の内容を調べます。終わった用事を一覧から外したり、以前の会話を一覧に戻したりする操作は、別に頼めます。

**[2ページの早見表を読む（PDF）](conversation-guide.ja.pdf)**　架空の8件を例に、候補に挙がった3件のうち、実際に保管したのが1件だった理由を説明します。

| やりたいこと | こんなふうに頼めます | エージェント用の手順 |
|---|---|---|
| [続きを考えたい会話を見つける](conversation-triage/README.md) | 「先週の Hermes で、私が決めることを先に教えて。完了した単発の依頼も理由付きで挙げて」 | [conversation-triage](conversation-triage/SKILL.md) |
| [終わった会話を保管する・戻す](conversation-archive/README.md) | 「前の表の 03〜05 のうち、今も完了している分だけ保管して」や「今回保管した 03 だけ戻して」 | [conversation-archive](conversation-archive/SKILL.md) |

**候補を見ただけでは履歴は変わりません。** 保管すると本文を残したまま通常の一覧から外れます。対象が決まっていれば、保管や復元だけを頼めます。

## 使い始めるには

`codex/custom` は独立したブランチです。使うスキルのディレクトリを丸ごと取得すると、手順、スクリプト、説明資料がそろいます。Codex の個人用スキルとして使う場合は、たとえば `~/.codex/skills/conversation-triage/SKILL.md` という配置になります。スキルを入れても、他のサービスの会話を読む権限や変更する権限が新たに付くことはありません。

## 判断の理由や実験を知りたいとき

- [分類の基準、設計の背景、モデルを比較した実験](conversation-triage/docs/README.md)
- [保管を別のエージェントに依頼する方法](conversation-archive/references/delegation.ja.md)と[実際に試して分かったこと](conversation-archive/references/experience.ja.md)
