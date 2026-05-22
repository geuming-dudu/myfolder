import streamlit as st
import requests
import pandas as pd
import plotly.express as px
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter
import re

# =========================
# 기본 설정
# =========================
st.set_page_config(
    page_title="GNews 언어데이터 분석 대시보드",
    layout="wide"
)

st.title("📰 GNews API 기반 언어데이터 분석 대시보드")
st.write("키워드를 입력하면 뉴스 데이터를 수집하고, 제목과 설명을 중심으로 언어데이터 분석을 수행합니다.")

# =========================
# 사이드바 입력
# =========================
st.sidebar.header("검색 조건 설정")

api_key = st.sidebar.text_input("d532e36aff3934763c41e49e84277c38", type="password")
keyword = st.sidebar.text_input("검색 키워드", value="China travel")
lang = st.sidebar.selectbox("언어 선택", ["en", "ko", "zh", "ja"], index=0)
country = st.sidebar.selectbox("국가 선택", ["us", "kr", "cn", "jp", "gb"], index=0)
max_results = st.sidebar.slider("뉴스 개수", 5, 50, 20)

search_button = st.sidebar.button("뉴스 데이터 수집 및 분석")

# =========================
# 뉴스 데이터 수집 함수
# =========================
def fetch_gnews(api_key, keyword, lang, country, max_results):
    url = "https://gnews.io/api/v4/search"
    
    params = {
        "q": keyword,
        "lang": lang,
        "country": country,
        "max": max_results,
        "apikey": api_key
    }
    
    response = requests.get(url, params=params)
    
    if response.status_code != 200:
        st.error(f"API 요청 실패: {response.status_code}")
        st.write(response.text)
        return pd.DataFrame()
    
    data = response.json()
    articles = data.get("articles", [])
    
    news_list = []
    for article in articles:
        news_list.append({
            "title": article.get("title"),
            "description": article.get("description"),
            "content": article.get("content"),
            "url": article.get("url"),
            "publishedAt": article.get("publishedAt"),
            "source": article.get("source", {}).get("name")
        })
    
    return pd.DataFrame(news_list)

# =========================
# 텍스트 전처리 함수
# =========================
def clean_text(text):
    text = str(text)
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"[^가-힣a-zA-Z\s]", " ", text)
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def tokenize_text(text):
    stopwords = [
        "the", "and", "is", "are", "to", "of", "in", "on", "for", "with",
        "a", "an", "by", "from", "as", "at", "that", "this", "it",
        "및", "그리고", "그러나", "하지만", "대한", "관련", "통해", "위해"
    ]
    
    words = text.split()
    words = [word for word in words if len(word) > 1]
    words = [word for word in words if word not in stopwords]
    return words

# =========================
# 메인 실행
# =========================
if search_button:
    if not api_key:
        st.warning("GNews API Key를 입력해주세요.")
    else:
        df = fetch_gnews(api_key, keyword, lang, country, max_results)
        
        if df.empty:
            st.warning("수집된 뉴스 데이터가 없습니다.")
        else:
            st.success(f"{len(df)}개의 뉴스 데이터를 수집했습니다.")

            # 날짜 처리
            df["publishedAt"] = pd.to_datetime(df["publishedAt"], errors="coerce")
            df["date"] = df["publishedAt"].dt.date

            # 분석용 텍스트
            df["analysis_text"] = (
                df["title"].fillna("") + " " + df["description"].fillna("")
            )
            df["clean_text"] = df["analysis_text"].apply(clean_text)

            all_text = " ".join(df["clean_text"])
            words = tokenize_text(all_text)
            word_count = Counter(words)

            freq_df = pd.DataFrame(
                word_count.items(),
                columns=["word", "frequency"]
            ).sort_values(by="frequency", ascending=False)

            # =========================
            # 뉴스 원본 데이터
            # =========================
            st.subheader("1. 수집된 뉴스 데이터")
            st.dataframe(df[["publishedAt", "source", "title", "description", "url"]])

            # =========================
            # 주요 지표
            # =========================
            st.subheader("2. 주요 지표")

            col1, col2, col3 = st.columns(3)
            col1.metric("뉴스 개수", len(df))
            col2.metric("언론사 수", df["source"].nunique())
            col3.metric("분석 단어 수", len(words))

            # =========================
            # 언론사별 기사 수
            # =========================
            st.subheader("3. 언론사별 뉴스 수")

            source_count = df["source"].value_counts().reset_index()
            source_count.columns = ["source", "count"]

            fig_source = px.bar(
                source_count,
                x="source",
                y="count",
                title="언론사별 뉴스 기사 수",
                text="count"
            )
            st.plotly_chart(fig_source, use_container_width=True)

            # =========================
            # 날짜별 기사 수
            # =========================
            st.subheader("4. 날짜별 뉴스 수")

            date_count = df["date"].value_counts().reset_index()
            date_count.columns = ["date", "count"]
            date_count = date_count.sort_values("date")

            fig_date = px.line(
                date_count,
                x="date",
                y="count",
                markers=True,
                title="날짜별 뉴스 기사 수"
            )
            st.plotly_chart(fig_date, use_container_width=True)

            # =========================
            # 단어 빈도 분석
            # =========================
            st.subheader("5. 단어 빈도 분석")

            top_n = st.slider("상위 단어 개수 선택", 5, 30, 15)

            top_words = freq_df.head(top_n)

            fig_words = px.bar(
                top_words,
                x="frequency",
                y="word",
                orientation="h",
                title=f"상위 {top_n}개 단어 빈도",
                text="frequency"
            )
            fig_words.update_layout(yaxis={"categoryorder": "total ascending"})
            st.plotly_chart(fig_words, use_container_width=True)

            # =========================
            # 워드클라우드
            # =========================
            st.subheader("6. 워드클라우드")

            if len(words) > 0:
                wc = WordCloud(
                    width=1000,
                    height=500,
                    background_color="white",
                    font_path=None
                ).generate_from_frequencies(word_count)

                fig, ax = plt.subplots(figsize=(12, 6))
                ax.imshow(wc, interpolation="bilinear")
                ax.axis("off")
                st.pyplot(fig)
            else:
                st.warning("워드클라우드를 만들 단어가 부족합니다.")

            # =========================
            # CSV 다운로드
            # =========================
            st.subheader("7. 분석 결과 다운로드")

            csv = df.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                label="뉴스 데이터 CSV 다운로드",
                data=csv,
                file_name="gnews_language_data.csv",
                mime="text/csv"
            )

            freq_csv = freq_df.to_csv(index=False).encode("utf-8-sig")

            st.download_button(
                label="단어 빈도 CSV 다운로드",
                data=freq_csv,
                file_name="gnews_word_frequency.csv",
                mime="text/csv"
            )