import subprocess
from urllib.parse import urlparse, quote
import requests

def create_merge_request(project_path, 
                        source_branch,
                        target_branch,
                        mr_title,
                        mr_description):

    api_url = get_api_url(project_path)
    personal_token = input("プロジェクトのトークンを入力してください。(「glpat-XXXXXX」の形式)")

    requests.post(
        api_url,
        headers={
            "PRIVATE-TOKEN": personal_token
        },
        json = {
            "source_branch": source_branch,
            "target_branch": target_branch,
            "title": mr_title,
            "description": mr_description
        }
    )
    
    return "マージリクエストの作成に成功しました。"

def get_api_url(project_path):
    # API URLを作成

    # リモートURLを取得
    remote_url = get_remote_url(project_path)

    parsed_url = urlparse(remote_url)
    # リモートURLのドメインを取得
    remote_domain = parsed_url.netloc

    # リモートURLのパスを取得
    remote_path = parsed_url.path.strip("/")
    remote_path = remote_path.removesuffix(".git")
    project_id = quote(remote_path, safe="")

    # API URLを作成
    api_url = f"https://{remote_domain}/api/v4/projects/{project_id}/merge_requests"

    return api_url


def get_remote_url(project_path):
    remote_url = subprocess.run(
        ["git", "remote", "get-url", "origin"],
        cwd=project_path,
        capture_output=True,
        text=True,
        check=True
    )

    return remote_url.stdout.strip()