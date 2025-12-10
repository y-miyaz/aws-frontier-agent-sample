#!/usr/bin/env python3
import json
import os
import requests
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

def main():
    pr_number = os.environ["PR_NUMBER"]
    repo = os.environ["GITHUB_REPOSITORY"]  # owner/repo
    token = os.environ["GITHUB_TOKEN"]

    result_file = REPO_ROOT / "spec-consistency-result.json"
    comments = json.loads(result_file.read_text(encoding="utf-8"))

    if not comments:
        body = "✅ 設計とコードの整合性チェック：問題は検出されませんでした。"
    else:
        lines = ["### 設計⇔コード 整合性チェック結果（Bedrock エージェント）", ""]
        for c in comments:
            lines.append(
                f"- **[{c.get('severity','INFO')}]** {c.get('file','(no file)')}:{c.get('line','-')}  \n"
                f"  {c.get('message')}"
            )
        body = "\n".join(lines)

    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }
    resp = requests.post(url, headers=headers, json={"body": body})
    resp.raise_for_status()

if __name__ == "__main__":
    main()
