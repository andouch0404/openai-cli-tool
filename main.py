from openai import OpenAI, OpenAIError
import sys
import json

def main():

    try:
        client = OpenAI()
    except OpenAIError:
        sys.exit("OpenAI APIの設定に問題があります。APIキーを確認してください。")

    print("=================================")
    print("       AI Chat CLI")
    print("=================================")
    print("AI  > こんにちは！何か質問してください。（/help でコマンド一覧を表示）")

    history = load_history()

    while True:
        #ユーザーにAIと会話する内容を入力をさせる
        user_input = input("You > ")

        if user_input == "":
            print("==========質問を入力してください==========" + "\n")
            continue
        elif user_input == "/exit":
            sys.exit("==========アプリを終了しました==========")
        elif user_input == "/history":
            show_history(history)
            continue
        elif user_input == "/clear":
            history.clear()
            save_history(history)
            print("==========会話履歴をすべて削除しました==========" + "\n")
            continue
        elif user_input == "/help":
            show_help()
            continue

        message = {
            "role":"user",
            "content":user_input
        }

        input_history = history + [message]
        response = client.responses.create(
            model="gpt-5-mini",
            input=input_history #ユーザーの入力と過去のやり取りを渡す
        )
        
        history.append(message)

        # AIの回答を出力
        response_text = response.output_text
        print("AI  > " + response_text + "\n")
        
        message = {
            "role":"assistant",
            "content":response_text
        }
        history.append(message)
        save_history(history)
        
def show_history(history):
    if not history:
        print("==========会話履歴はありません==========" + "\n")
        return
    
    print("\n" + "==========会話履歴を表示==========")
    for message in history:
        role = message ["role"]
        content = message ["content"]

        if role == "user" :
            print("You > " + content)
        elif role == "assistant":
            print("AI > " + content + "\n")

    print("=================================" + "\n")

def show_help():
    print("==========コマンド一覧==========")
    print("/exit    : アプリ終了")
    print("/history : 会話履歴を表示")
    print("/clear   : 会話履歴を削除")
    print("/help    : コマンド一覧を表示")
    print("================================" + "\n")

def load_history():
    try:
        with open("data.json", "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []
    

def save_history(history):
    with open("data.json", "w", encoding="utf-8") as file:
        json.dump(history, file)
    # json学習：withはJavaでいうtry-with-resources文
    # as file は、開いたdata.jsonを取り扱うための操作用オブジェクト


if __name__ == "__main__":
    main()