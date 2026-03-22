import re
import streamlit as st
from transformers import pipeline


@st.cache_resource(show_spinner="모델 로딩 중...")
def load_model():
    return pipeline(
        "sentiment-analysis",
        model="hun3359/klue-bert-base-sentiment",
        truncation=True,
        max_length=512,
        top_k=1,  # 가장 높은 감정 1개만 반환
    )


# 감정 레이블 → 이모지 + 극성(긍정/부정/중립) 매핑
_EMOTION_MAP = {
    "만족스러운":           ("😊", "긍정"),
    "기쁨":                ("😄", "긍정"),
    "느긋":                ("😌", "긍정"),
    "신이 난":             ("🎉", "긍정"),
    "편안한":              ("🛋️", "긍정"),
    "감사하는":            ("🙏", "긍정"),
    "흥분":                ("🤩", "긍정"),
    "자신하는":            ("💪", "긍정"),
    "안도":                ("😮‍💨", "긍정"),
    "신뢰하는":            ("🤝", "긍정"),
    "뿌듯한":              ("🥹", "긍정"),
    "설레는":              ("💓", "긍정"),
    "사랑하는":            ("❤️", "긍정"),
    "분노":                ("😡", "부정"),
    "슬픔":                ("😢", "부정"),
    "불안":                ("😰", "부정"),
    "우울한":              ("😞", "부정"),
    "짜증내는":            ("😤", "부정"),
    "걱정스러운":          ("😟", "부정"),
    "두려운":              ("😱", "부정"),
    "외로운":              ("🫂", "부정"),
    "후회되는":            ("😔", "부정"),
    "실망한":              ("😞", "부정"),
    "좌절한":              ("😩", "부정"),
    "스트레스 받는":       ("😫", "부정"),
    "눈물이 나는":         ("😭", "부정"),
    "부끄러운":            ("😳", "부정"),
    "억울한":              ("😤", "부정"),
    "초조한":              ("😰", "부정"),
    "괴로워하는":          ("😫", "부정"),
    "상처":                ("💔", "부정"),
    "낙담한":              ("😔", "부정"),
    "배신당한":            ("💔", "부정"),
    "질투하는":            ("😤", "부정"),
    "혼란스러운":          ("😵", "중립"),
    "혼란스러운(당황한)":  ("😵", "중립"),
    "당혹스러운":          ("😳", "중립"),
    "당황":                ("😳", "중립"),
    "회의적인":            ("🤔", "중립"),
    "조심스러운":          ("😬", "중립"),
    "방어적인":            ("🛡️", "중립"),
    "안달하는":            ("😤", "중립"),
    "툴툴대는":            ("😒", "중립"),
    "염세적인":            ("😒", "부정"),
    "구역질 나는":         ("🤢", "부정"),
    "악의적인":            ("😈", "부정"),
    "혐오스러운":          ("🤢", "부정"),
    "노여워하는":          ("😠", "부정"),
    "마비된":              ("😶", "중립"),
    "환멸을 느끼는":       ("😤", "부정"),
    "죄책감의":            ("😔", "부정"),
    "성가신":              ("😒", "부정"),
    "가난한 불우한":       ("😢", "부정"),
    "취약한":              ("😟", "부정"),
    "희생된":              ("😢", "부정"),
    "고립된":              ("😢", "부정"),
    "고립된(당황한)":      ("😢", "부정"),
    "비통한":              ("😭", "부정"),
    "한심한":              ("😔", "부정"),
    "버려진":              ("😢", "부정"),
    "충격 받은":           ("😱", "중립"),
    "열등감":              ("😔", "부정"),
    "남의 시선을 의식하는": ("👀", "중립"),
    "수치스러운":          ("😳", "부정"),
}


def _get_emoji_polarity(label: str):
    """이모지와 극성 반환. 매핑에 없으면 기본값."""
    return _EMOTION_MAP.get(label, ("🤔", "중립"))


def split_sentences(text: str) -> list:
    """문장 부호 + 한국어 연결어미 기준으로 절 분리"""
    parts = re.split(r'(?<=[.!?\n])\s*', text)
    result = []
    for part in parts:
        clauses = re.split(r'(?<=는데)\s+|(?<=지만)\s+|(?<=어서)\s+|(?<=니까)\s+', part)
        result.extend([c.strip() for c in clauses if c.strip()])
    return result


def _run(model, text: str) -> dict:
    """단일 텍스트 추론 → 감정 dict 반환"""
    raw = model(text)[0]  # top_k=1 이므로 리스트 1개
    label = raw[0]["label"]
    score = raw[0]["score"]
    emoji, polarity = _get_emoji_polarity(label)
    return {"label": label, "emoji": emoji, "polarity": polarity, "score": score}


def analyze(text: str) -> dict:
    text = text.strip()
    if not text:
        return {"error": True, "message": "텍스트를 입력해주세요."}
    try:
        model = load_model()
        sentences = split_sentences(text)

        # 단일 절 → 직접 분석
        if len(sentences) <= 1:
            return _run(model, text)

        # 복문 → 절별 분석 후 집계
        chunk_results = []
        for sent in sentences:
            r = _run(model, sent)
            r["text"] = sent
            chunk_results.append(r)

        # 극성별 평균 점수로 대표 감정 선택
        polarity_scores: dict = {}
        for r in chunk_results:
            polarity_scores.setdefault(r["polarity"], []).append((r["score"], r))
        # 긍정 극성이 있으면 그 중 최고 점수 감정을 대표로
        for pol in ["긍정", "부정", "중립"]:
            if pol in polarity_scores:
                best = max(polarity_scores[pol], key=lambda x: x[0])[1]
                return {
                    **best,
                    "chunked": True,
                    "chunk_count": len(chunk_results),
                    "chunk_results": chunk_results,
                }
    except Exception as e:
        return {"error": True, "message": f"분석 중 오류가 발생했습니다: {e}"}


def analyze_batch(texts: list) -> list:
    return [analyze(t) for t in texts]
