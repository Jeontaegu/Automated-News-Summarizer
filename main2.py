from datetime import datetime
import getpass
import json
import os
import re
import smtplib
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from google import genai
import requests

# ---------------------------------------------------------
# 1. API 키 세팅 (환경변수에서 로드)
# ---------------------------------------------------------
NAVER_CLIENT_ID = os.environ.get("NAVER_CLIENT_ID", "")
NAVER_CLIENT_SECRET = os.environ.get("NAVER_CLIENT_SECRET", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

if not all([NAVER_CLIENT_ID, NAVER_CLIENT_SECRET, GEMINI_API_KEY]):
    raise ValueError(
        "필수 환경변수(NAVER_CLIENT_ID, NAVER_CLIENT_SECRET, GEMINI_API_KEY)가"
        " 설정되지 않았습니다."
    )

# Gemini API 클라이언트 설정
client = genai.Client(api_key=GEMINI_API_KEY)


# ---------------------------------------------------------
# 2. 기사 본문 스크래핑 함수 (네이버 뉴스 기준)
# ---------------------------------------------------------
def get_article_text(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(res.text, "html.parser")

        # 네이버 뉴스 본문이 담긴 id (dic_area) 추출
        article = soup.find("article", id="dic_area")
        if article:
            return article.text.strip()
        return None
    except Exception as e:
        print(f"스크래핑 에러: {e}")
        return None


# ---------------------------------------------------------
# 3. Gemini 3줄 요약 함수
# ---------------------------------------------------------
def summarize_text_with_gemini(text):
    if not text:
        return "기사 본문을 불러오지 못해 요약할 수 없습니다."

    try:
        prompt = (
            "너는 뉴스 기사 요약 전문가야. 다음 기사 본문을 반드시 '3줄'로"
            f" 요약해줘.\n\n[기사 본문]\n{text}"
        )

        # google-genai SDK 최신 호출 방식 적용
        response = client.models.generate_content(
            model="gemini-2.5-flash", contents=prompt
        )
        return response.text

    except Exception as e:
        return f"요약 중 오류 발생: {e}"


# ---------------------------------------------------------
# 4. 이메일 전송 함수
# ---------------------------------------------------------
def send_email(message_body, keyword):
    print("=== 이메일 전송 프로그램 ===")

    # 환경변수가 있으면 사용하고, 없으면 로컬 터미널에서 직접 입력받음 (GitHub Actions 호환)
    sender_email = os.environ.get("SENDER_EMAIL") or input(
        "보내는 사람의 Gmail 주소: "
    )
    sender_password = os.environ.get("SENDER_PASSWORD") or getpass.getpass(
        "Gmail 앱 비밀번호 (16자리): "
    )
    receiver_email = os.environ.get("RECEIVER_EMAIL") or input(
        "받는 사람의 이메일 주소: "
    )

    kr_time = datetime.now(ZoneInfo("Asia/Seoul"))
    current_time_kr = kr_time.strftime("%Y-%m-%d %H:%M")
    subject = f"{current_time_kr} Keyword : {keyword}"

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = receiver_email
    msg["Subject"] = subject
    msg.attach(MIMEText(message_body, "plain"))

    server = None
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        print("\n✅ 이메일이 성공적으로 전송되었습니다!")

    except smtplib.SMTPAuthenticationError:
        print(
            "\n❌ 로그인 실패: 이메일 주소나 앱 비밀번호를 다시 확인해주세요."
        )
    except Exception as e:
        print(f"\n❌ 오류가 발생했습니다: {e}")

    finally:
        if server:
            server.quit()


# ---------------------------------------------------------
# 5. 메인 실행부
# ---------------------------------------------------------
if __name__ == "__main__":
    keyword = "부동산"  # 원하는 키워드 작성
    encText = urllib.parse.quote(keyword)
    url = f"https://openapi.naver.com/v1/search/news?query={encText}&display=100&start=1&sort=sim"

    request = urllib.request.Request(url)
    request.add_header("X-Naver-Client-Id", NAVER_CLIENT_ID)
    request.add_header("X-Naver-Client-Secret", NAVER_CLIENT_SECRET)

    response = urllib.request.urlopen(request)
    rescode = response.getcode()

    if rescode == 200:
        cnt = 1
        response_body = response.read()
        data = json.loads(response_body.decode("utf-8"))
        total = "=== [AI 기술] 네이버 뉴스 3줄 요약 (Powered by Gemini) ===\n"

        for item in data["items"]:
            clean_title = re.sub(r"<[^>]*>", "", item["title"])
            news_link = item["link"]

            if "n.news.naver.com" in news_link:
                print(f"[{cnt}] 제목: {clean_title}")
                total += f"[{cnt}] 제목: {clean_title}\n"
                print(f"링크: {news_link}")
                total += f"링크: {news_link}\n"

                article_body = get_article_text(news_link)
                summary = summarize_text_with_gemini(article_body)
                print("[3줄 요약]")
                total += "[3줄 요약]\n"
                print(summary)
                total += summary + "\n"

                cnt += 1
                print("-" * 60)

            if cnt == 4:
                break

        print(total)
        send_email(total, keyword)
    else:
        print("Error Code:" + str(rescode))
