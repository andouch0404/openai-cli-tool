import os

def read_file(project_path, relative_path):
    # プロジェクト内の相対パスしか受け取っていないため、絶対パスへ再構築する
    absolute_path = os.path.join(project_path, relative_path)

    with open(absolute_path, "r", encoding="utf-8") as file:
        content = file.read()

    print("ファイル修正中...")
    return content



def write_file(project_path, relative_path, content):
    # プロジェクト内の相対パスしか受け取っていないため、絶対パスへ再構築する
    absolute_path = os.path.join(project_path, relative_path)

    with open(absolute_path, "w", encoding="utf-8") as file:
        file.write(content)

    print("ファイル修正完了")
    
    return "ファイルの書き込みに成功しました。"
