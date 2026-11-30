!pip install -q google-genai

import urllib.request
import urllib.parse
import json
import requests
from bs4 import BeautifulSoup
import re
from google import genai
from google.colab import userdata
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import getpass
from datetime import datetime
from zoneinfo import ZoneInfo

# ---------------------------------------------------------
# 1. Colab 보안 비밀에서 API 키 불러오기
# ---------------------------------------------------------
NAVER_CLIENT_ID = userdata.get('NAVER_CLIENT_ID')
NAVER_CLIENT_SECRET = userdata.get('NAVER_CLIENT_SECRET')
GEMINI_API_KEY = userdata.get('GEMINI_API_KEY')

client = genai.Client(api_key=GEMINI_API_KEY)
MODEL_NAME = 'gemini-3.5-flash'

# ---------------------------------------------------------
# 2. 기사 본문 스크래핑 함수 (네이버 뉴스 기준)
# ---------------------------------------------------------
def get_article_text(url):
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        res = requests.get(url, headers=headers)
        soup = BeautifulSoup(res.text, 'html.parser')

        article = soup.find('article', id='dic_area')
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
        prompt = f"너는 뉴스 기사 요약 전문가야. 다음 기사 본문을 반드시 '3줄'로 요약해줘.\n\n[기사 본문]\n{text}"

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
        )
        return response.text

    except Exception as e:
        return f"요약 중 오류 발생: {e}"

# ---------------------------------------------------------
# 4. 메인 실행부
# ---------------------------------------------------------
keyword = "삼성전자"
encText = urllib.parse.quote(keyword)
url = "https://openapi.naver.com/v1/search/news?query=" + encText + "&display=100&start=1&sort=sim"

request = urllib.request.Request(url)
request.add_header("X-Naver-Client-Id", NAVER_CLIENT_ID)
request.add_header("X-Naver-Client-Secret", NAVER_CLIENT_SECRET)

response = urllib.request.urlopen(request)
rescode = response.getcode()

total = ""

if rescode == 200:
    cnt = 1
    response_body = response.read()
    data = json.loads(response_body.decode('utf-8'))
    total += "=== [AI 기술] 네이버 뉴스 3줄 요약 (Powered by Gemini) ===\n"

    for i, item in enumerate(data['items'], 1):
        clean_title = re.sub(r'<[^>]*>', '', item['title'])
        news_link = item['link']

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
else:
    print("Error Code:" + str(rescode))

print(total)

# ---------------------------------------------------------
# 5. 이메일 전송 함수 (보안 비밀 우선 확인 후 없으면 직접 입력)
# ---------------------------------------------------------
def get_secret_or_none(key_name):
    try:
        return userdata.get(key_name)
    except userdata.SecretNotFoundError:
        return None

def send_email(message_body):
    print("=== 이메일 전송 프로그램 ===")

    sender_email = get_secret_or_none("SENDER_EMAIL") or input("보내는 사람의 Gmail 주소: ")
    sender_password = get_secret_or_none("SENDER_PASSWORD") or getpass.getpass("Gmail 앱 비밀번호 (16자리): ")
    receiver_email = get_secret_or_none("RECEIVER_EMAIL") or input("받는 사람의 이메일 주소: ")

    kr_time = datetime.now(ZoneInfo("Asia/Seoul"))
    current_time_kr = kr_time.strftime("%Y-%m-%d %H:%M")
    subject = f"{current_time_kr} Keyword : {keyword}"

    msg = MIMEMultipart()
    msg['From'] = sender_email
    msg['To'] = receiver_email
    msg['Subject'] = subject
    msg.attach(MIMEText(message_body, 'plain'))

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.send_message(msg)
        print("\n✅ 이메일이 성공적으로 전송되었습니다!")

    except smtplib.SMTPAuthenticationError:
        print("\n❌ 로그인 실패: 이메일 주소나 앱 비밀번호를 다시 확인해주세요.")
    except Exception as e:
        print(f"\n❌ 오류가 발생했습니다: {e}")

    finally:
        server.quit()

if total:
    send_email(total)
