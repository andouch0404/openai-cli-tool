from openai import OpenAI, OpenAIError
import sys
import os
import json

from tools import file_tools, git_tools, gitlab_tools

TOOL_NAME_READ_FILE = "read_file"
ARG_KEY_READ_PATH = "read_path"

TOOL_NAME_WRITE_FILE = "write_file"
ARG_KEY_WRITE_PATH = "write_path"
ARG_KEY_WRITE_CONTENT = "write_content"

TOOL_NAME_CREATE_BRANCH = "create_branch"
ARG_KEY_BRANCH_NAME = "branch_name"

TOOL_NAME_GIT_DIFF = "git_diff"
ARG_KEY_DIFF_CONTENT = "git_diff_content"

TOOL_NAME_GIT_ADD_COMMIT_PUSH = "git_add_commit_push"
ARG_KEY_ADD_FILE = "git_add_file"
ARG_KEY_COMMIT_MESSAGE = "git_commit_message"

TOOL_NAME_GITLAB_CREATE_MR = "gitlab_crate_mr"
ARG_KEY_MR_TITLE = "gitlab_mr_title"
ARG_KEY_MR_DESCRIPTION = "gitlab_mr_description"

def main():

    try:
        client = OpenAI()
    except OpenAIError:
        sys.exit("OpenAI APIの設定に問題があります。APIキーを確認してください。")

    print("=================================")
    print("       AI Agent CLI")
    print("=================================")

    # 過去の質問・回答を保持
    history = []
    tools = create_tools()

    project_path = input("修正したいプロジェクトのルートディレクトリ(git コマンドが有効なもの)を入力してください: ")
    # 修正するプロジェクトのファイル構成を取得
    file_list = get_list_files(project_path)
    # ファイル構成とともに、修正依頼の基本メッセージを作成
    agent_message = create_agent_message(file_list)
    history.append(agent_message)

    target_branch = input("マージ先のブランチ名を入力してください: ")

    while True:
        # ユーザーにAIと会話する内容を入力をさせる
        user_input = input("You > ")

        if user_input == "":
            print("==========質問を入力してください==========" + "\n")
            continue

        # 質問をメモリ上に保存
        question_message = {
            "role": "user",
            "content": user_input
        }
        history.append(question_message)

        source_branch = ""
        while True:
        # AIがToolを必要とする間、Toolの実行と結果の取得を繰り返す

            # AIに会話履歴と使用可能なToolを渡す
            response_tool = client.responses.create(
                model="gpt-5-mini",
                input=history, # ファイル構成 + 過去の質問/回答 + 今回の質問
                tools=tools #LLMが使用できるツール群
            )

            # 今回のAIレスポンスで実行したToolの結果を保持
            # 結果が空の場合は、Toolの実行が不要だったと判断してループを終了する
            tool_results = []

            # AIが必要と判断したツールに応じてメソッドを実行
            for output in response_tool.output:
                if output.type != "function_call":
                    continue 

                arguments = json.loads(output.arguments)
                

                # 修正用のブランチを作成
                if output.name == TOOL_NAME_CREATE_BRANCH:
                    source_branch = arguments[ARG_KEY_BRANCH_NAME]
                    result = git_tools.git_create_branch(project_path, source_branch)

                    tool_result = {
                        "type": "function_call_output",
                        "call_id": output.call_id,
                        "output": result 
                    }
                    tool_results.append(tool_result)

                # 修正候補のファイルを読み取り
                if output.name == TOOL_NAME_READ_FILE:
                    relative_path = arguments[ARG_KEY_READ_PATH]

                    file_text = file_tools.read_file(project_path, relative_path)

                    tool_result = {
                        "type": "function_call_output",
                        "call_id": output.call_id,
                        "output": file_text 
                    }
                    tool_results.append(tool_result)

                # ファイルの修正実行
                if output.name == TOOL_NAME_WRITE_FILE:
                    relative_path = arguments[ARG_KEY_WRITE_PATH]
                    modify_content = arguments[ARG_KEY_WRITE_CONTENT]

                    result = file_tools.write_file(project_path, relative_path, modify_content)

                    tool_result = {
                        "type": "function_call_output",
                        "call_id": output.call_id,
                        "output": result 
                    }
                    tool_results.append(tool_result)

                # Gitの変更内容を取得
                if output.name == TOOL_NAME_GIT_DIFF:
                    result = git_tools.git_diff(project_path)

                    tool_result = {
                       "type": "function_call_output",
                       "call_id": output.call_id,
                       "output": result 
                    }
                    tool_results.append(tool_result)

                # add、commit、push を実行
                if output.name == TOOL_NAME_GIT_ADD_COMMIT_PUSH:
                    add_files = arguments[ARG_KEY_ADD_FILE]
                    commit_message = arguments[ARG_KEY_COMMIT_MESSAGE]

                    result_add = git_tools.git_add(project_path, add_files)
                    result_commit = git_tools.git_commit(project_path, commit_message)
                    result_push = git_tools.git_push(project_path, source_branch)

                    tool_result = {
                       "type": "function_call_output",
                       "call_id": output.call_id,
                       "output": result_add + result_commit + result_push
                    }
                    tool_results.append(tool_result)

                if output.name == TOOL_NAME_GITLAB_CREATE_MR:
                    mr_title = arguments[ARG_KEY_MR_TITLE]
                    mr_description = arguments[ARG_KEY_MR_DESCRIPTION]
                    result = gitlab_tools.create_merge_request(
                        project_path, 
                        source_branch,
                        target_branch,
                        mr_title,
                        mr_description)

                    tool_result = {
                       "type": "function_call_output",
                       "call_id": output.call_id,
                       "output": result
                    }
                    tool_results.append(tool_result)

            if not tool_results:
                # ツールの使用を要求しない場合は、このtool用ループを抜ける
                break

            # ツールの実行結果を保持しておく
            history.extend(response_tool.output)
            history.extend(tool_results)


        print("==========修正が完了しました。==========" + "\n")

def create_tools():
    # properties: AIから受け取るデータのキーを指定する
    # required: データを要求する
    # "additionalProperties": False: 要求したデータ以外は送らないよう指定する
    tools = [
        {
            # 修正候補のファイルを読み取り
            "type": "function",
            "name": TOOL_NAME_READ_FILE,
            "description": "ファイルを読み取ります。",
            "parameters": {
                "type": "object",
                "properties": {
                    # 読み取りたいファイルのパス
                    ARG_KEY_READ_PATH: {
                        "type": "string",
                        "description": "プロジェクトルートからの相対パス"
                    }
                },
                "required": [ARG_KEY_READ_PATH],
                "additionalProperties": False
            }
        },
        {
            # 修正内容をファイルに書き込み
            "type": "function",
            "name": TOOL_NAME_WRITE_FILE,
            "description": "指定されたファイルに指定された内容を書き込みます。",
            "parameters": {
                "type": "object",
                "properties": {
                    # 修正対象のファイルパス
                    ARG_KEY_WRITE_PATH: {
                        "type": "string",
                        "description": "プロジェクトルートからの相対パス"
                    },
                    # 修正内容
                    ARG_KEY_WRITE_CONTENT: {
                        "type": "string",
                        "description": "ファイルに書き込む内容"
                    }
                },
                "required": [ARG_KEY_WRITE_PATH, ARG_KEY_WRITE_CONTENT],
                "additionalProperties": False
            }
        },
        {
            # Git の 修正用ブランチ作成
            "type": "function",
            "name": TOOL_NAME_CREATE_BRANCH,
            "description": "修正用のブランチを作成し、チェックアウトします。",
            "parameters": {
                "type": "object",
                "properties": {
                    # 修正用のブランチ名
                    ARG_KEY_BRANCH_NAME: {
                        "type": "string",
                        "description": """
                        修正用のブランチ名。
                        命名規則: feature/<内容>
                        内容は英小文字とアンダーバーを使用する。
                        例: feature/login_error
                        """
                    }
                },
                "required": [ARG_KEY_BRANCH_NAME],
                "additionalProperties": False
            }
        },
        {
            # 変更差分確認
            "type": "function",
            "name": TOOL_NAME_GIT_DIFF,
            "description": "現在のGit作業ツリーの変更内容を取得します。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
                "additionalProperties": False
            }
        },
        {
            # Git の add/commit/push
            "type": "function",
            "name": TOOL_NAME_GIT_ADD_COMMIT_PUSH,
            "description": "ファイルの修正が完了した後、指定されたファイルをgit addし、git commitしてリモートブランチへpushします。",
            "parameters": {
                "type": "object",
                "properties": {
                    # addしたいファイル一覧
                    ARG_KEY_ADD_FILE: {
                        "type": "array", # ファイル一覧を配列で受け取る
                        "items": {
                            "type": "string"
                        },
                        "description": "git addするファイルのパス一覧"
                    },
                    # コミットメッセージ
                    ARG_KEY_COMMIT_MESSAGE: {
                        "type": "string",
                        "description": "コミットメッセージ"
                    }
                },
                "required": [ARG_KEY_ADD_FILE, ARG_KEY_COMMIT_MESSAGE],
                "additionalProperties": False
            }
        },
        {
            # Gitlab の MR作成
            "type": "function",
            "name": TOOL_NAME_GITLAB_CREATE_MR,
            "description": "GitLabにマージリクエストを作成します。",
            "parameters": {
                "type": "object",
                "properties": {
                    # MR説明文
                    ARG_KEY_MR_TITLE: {
                        "type": "string",
                        "description": "マージリクエスト作成時のタイトル"
                    },    
                    # MR説明文
                    ARG_KEY_MR_DESCRIPTION: {
                        "type": "string",
                        "description": "マージリクエスト作成時の修正内容説明文"
                    }
                },
                "required": [ARG_KEY_MR_TITLE, ARG_KEY_MR_DESCRIPTION],
                "additionalProperties": False
            }
        }
    ]

    return tools

def get_list_files(project_path):
    # ユーザーが入力した、修正したいソースコードが置かれているパスから、
    # その配下のファイル構成を取得する。
    # AIは、このファイル構成・ファイル名から、どのファイルを修正すべきかを判断する。
    files = []
    for root, dirs, filenames in os.walk(project_path):
        for filename in filenames:
            # 安全性のため、絶対パスではなくプロジェクト内の相対パスを渡す
            relative_path = os.path.relpath(
                os.path.join(root, filename),
                project_path
            )
            files.append(relative_path)

    return files

def create_agent_message(file_list):
    agent_message = {
        "role": "developer",
        "content": f"""
        あなたはあるプロジェクトのソースコードを修正する担当者です。
        以下の手順で、ソースコードを修正してください。

        1. 修正依頼を受ける
        2. 修正用のブランチを作成する
        3. 以下のファイル構成を参考に、修正候補のファイルを読み取る
        --- ファイル構成 ---
        {"\n".join(file_list)}
        --- ファイル構成ここまで ---
        4. 修正依頼内容を充たすよう、ファイルを更新する
        5. 変更差分を確認し、編集内容が正しいことを確認する
        6. git add と git commit と git push を実行する
        7. Gitlab上でマージリクエストを作成する

        以下、修正依頼内容となります。
        """
    }
    return agent_message
    


if __name__ == "__main__":
    main()