import subprocess

def git_create_branch(project_path, branch_name):
    subprocess.run(
        ["git", "checkout", "-b", branch_name],
        cwd=project_path,
        check=True
    )

    print("ブランチ作成完了")
    return "ブランチの作成に成功しました。"

def git_diff(project_path):
    result = subprocess.run(
        ["git", "diff"],
        cwd=project_path,
        capture_output=True,
        text=True,
        check=True,
        encoding="utf-8"
    )
    return result.stdout

def git_add(project_path, add_files):
    for add_file in add_files:
        subprocess.run(
            ["git", "add", add_file],
            cwd=project_path,
            check=True
        )

    return "git addの実行に成功しました。"

def git_commit(project_path, commit_message):
    subprocess.run(
        ["git", "commit", "-m", commit_message],
        cwd=project_path,
        check=True
    )

    return "git commitの実行に成功しました。"

def git_push(project_path, branch_name):
    subprocess.run(
        ["git", "push", "--set-upstream", "origin", branch_name],
        cwd=project_path,
        check=True
    )
    
    return "git pushの実行に成功しました。"