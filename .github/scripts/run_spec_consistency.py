#!/usr/bin/env python3
import json
import os
import subprocess
from pathlib import Path

import boto3  #ランナーに 'boto3' を入れておく

REPO_ROOT = Path(__file__).resolve().parents[2]

def get_unified_diff() -> str:
    base_ref = os.environ["GITHUB_BASE_REF"]  # 例: "develop"
    head_sha = os.environ["GITHUB_SHA"]

    # base を fetch して diff を取得
    subprocess.run(["git", "fetch", "origin", base_ref], check=True)
    diff = subprocess.check_output(
        ["git", "diff", "--unified=0", f"origin/{base_ref}", head_sha],
        text=True,
    )
    return diff

def load_design_docs():
    docs = []
    for md in REPO_ROOT.glob("spec/**/*.md"):
        docs.append({
            "path": str(md.relative_to(REPO_ROOT)),
            "content": md.read_text(encoding="utf-8")
        })
    return docs

def invoke_bedrock_agent(payload: dict) -> dict:
    agent_id = os.environ["BEDROCK_AGENT_ID"]
    agent_alias_id = os.environ.get("BEDROCK_AGENT_ALIAS_ID", "TST")  # エージェントエイリアス
    client = boto3.client("bedrock-agent-runtime", region_name=os.environ["AWS_REGION"])

    response = client.invoke_agent(
        agentId=agent_id,
        agentAliasId=agent_alias_id,
        sessionId=os.environ.get("GITHUB_RUN_ID", "local-session"),
        inputText=json.dumps(payload),
    )
    # レスポンスから text を組み立て（簡略版）
    chunks = []
    for event in response["completion"]:
        if "chunk" in event:
            chunks.append(event["chunk"]["bytes"].decode("utf-8"))
    full_text = "".join(chunks)
    return json.loads(full_text)

def main():
    pr_number = os.environ["PR_NUMBER"]

    payload = {
        "pr": {
            "number": pr_number,
            "base_branch": os.environ["GITHUB_BASE_REF"],
            "head_branch": os.environ["GITHUB_HEAD_REF"],
            "diff": get_unified_diff(),
        },
        "design_docs": load_design_docs(),
    }

    result = invoke_bedrock_agent(payload)
    # GitHub Actions に渡せるようにファイルに書き出す
    out_path = REPO_ROOT / "spec-consistency-result.json"
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"::set-output name=result_file::{out_path}")

if __name__ == "__main__":
    main()
