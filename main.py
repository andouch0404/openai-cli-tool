from openai import OpenAI, OpenAIError
import sys
import numpy
from spire.pdf import PdfDocument
from spire.pdf import PdfTextExtractOptions
from spire.pdf import PdfTextExtractor
from spire.pdf import SpireException


def main():

    try:
        client = OpenAI()
    except OpenAIError:
        sys.exit("OpenAI APIの設定に問題があります。APIキーを確認してください。")

    print("=================================")
    print("       AI Chat CLI")
    print("=================================")
    print("AI  > こんにちは！PDFファイルを基に、何か質問してください。")

    # ユーザーにPDFファイルを読み込ませる
    while True:
        pdf_path = input("PDFファイルのパスを入力してください: ")

        try:
            # PDFファイルからテキストを抽出
            pdf_text = extract_text_from_pdf(pdf_path)
            # テキストをチャンク化→embeddingし、チャンクとembeddingの対応表を取得
            pdf_documents = create_pdf_embedding(pdf_text)
            break
        except SpireException:
            print("PDFファイルを読み込めませんでした。")

    # 過去の質問・回答を保持
    history = []

    while True:
        # ユーザーにAIと会話する内容を入力をさせる
        user_input = input("You > ")
        if user_input == "":
            print("==========質問を入力してください==========" + "\n")
            continue

        # 質問をメモリ上に保存
        question_message = {
            "role":"user",
            "content":user_input
        }
        history.append(question_message)
        
        # ユーザーの質問をembedding
        response_emb = client.embeddings.create(
            model="text-embedding-3-small",
            input=user_input
            )
        question_embedding = response_emb.data[0].embedding

        # コサイン類似度とチャンクの対応表を取得
        cosine_similarities = create_chunk_and_similarities(
            pdf_documents, 
            question_embedding
            )

        # コサイン類似度が最も高いチャンク(テキスト)を取得
        most_similar_chunk = get_most_similar_chunk(cosine_similarities)

        # RAGとしてのメッセージ用に編集
        rag_message  = create_rag_message(most_similar_chunk)

        # AIの回答を取得
        response_answer = client.responses.create(
            model="gpt-5-mini",
            input=history + [rag_message] # 過去の質問/回答 + 今回の質問 + RAG用文章
        )

        # AIの回答を出力
        response_text = response_answer.output_text
        print("AI  > " + response_text + "\n")

        # AIの回答をメモリ上に保存
        assistant_message = {
            "role":"assistant",
            "content":response_text
        }
        history.append(assistant_message)


def create_pdf_embedding(pdf_text):
    # PDFをチャンクに分割し、チャンクごとのembeddingを作成
    # 最終的に、チャンクとembeddingの対応表としての辞書返す

    try:
        client = OpenAI()
    except OpenAIError:
        sys.exit("OpenAI APIの設定に問題があります。APIキーを確認してください。")

    # 固定の文字数で分割する
    chunk_number = 300

    documents = []
    for i in range(0, len(pdf_text), chunk_number):
        # チャンクを作成
        chunk = pdf_text[i:i+chunk_number]

        # チャンクのembeddingを作成
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=chunk
        )
        embedding = response.data[0].embedding

        # チャンクとembeddingsの対応表となる辞書を作成
        data = {
            "chunk": chunk,
            "embedding": embedding
        }
        documents.append(data)

    return documents


def extract_text_from_pdf(pdf_path):
    # PDFからテキストを抽出
    with PdfDocument() as pdf:
        pdf.LoadFromFile(pdf_path)

        extract_options = PdfTextExtractOptions()
        extract_options.InSimpleExtraction = True

        whole_text = ""
        for i in range(pdf.Pages.Count):
            page = pdf.Pages.get_Item(i)
            text_extractor = PdfTextExtractor(page)
            text = text_extractor.ExtractText(extract_options)
            whole_text += text

        return whole_text

def create_chunk_and_similarities(pdf_documents, question_embedding):
    # コサイン類似度とチャンクの対応表を作成
    cosine_similarities = []

    for document in pdf_documents:
        # PDF内の各チャンクが、質問とどれだけ類似しているかをそれぞれ計算する
        cosine_similarity = calc_cosine_similarity(
            document["embedding"], 
            question_embedding
            )
        result = {
            "chunk": document["chunk"],
            "similarity": cosine_similarity
        }
        cosine_similarities.append(result)

    return cosine_similarities

def calc_cosine_similarity(vector_pdf, vector_question):
    # PDFのembeddingと質問のembeddingから、その類似度を算出する
    
    # 1.内積を計算
    dot_product = numpy.dot(vector_pdf, vector_question)
    # 2.vector_pdfの大きさを計算
    magnitude_pdf = numpy.linalg.norm(vector_pdf)
    # 3.vector_questionの大きさを計算
    magnitude_question = numpy.linalg.norm(vector_question)
    # 4.上記を用いてコサイン類似度を計算
    cosine_similarity = dot_product / (magnitude_pdf * magnitude_question)

    return cosine_similarity

def get_most_similar_chunk(cosine_similarities):
    # 類似度が高い順にソートし、先頭のチャンクを返す
    cosine_similarities.sort(
        key=lambda x: x["similarity"],
        reverse=True
    )
    return cosine_similarities[0]["chunk"]

def create_rag_message(most_similar_chunk):
    rag_message = {
        "role": "user",
        "content": f"""
        以下はPDFから検索された参考情報です。
        --- 参考情報 ---
        {most_similar_chunk}
        --- 参考情報ここまで ---
        この情報を参考にして、ユーザーの質問に回答してください。
        """
        }
    return rag_message

if __name__ == "__main__":
    main()