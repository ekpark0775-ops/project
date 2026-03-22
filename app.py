import calendar
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date, timedelta
import analyzer

st.set_page_config(page_title="나의 감정일기", page_icon="📔", layout="wide")

# ── 세션 상태 초기화 ───────────────────────────────────────────────
if "diary" not in st.session_state:
    # {"2026-03-22": {"text": ..., "emotion": ..., "emoji": ..., "polarity": ..., "score": ...}}
    st.session_state.diary = {}
if "cal_year" not in st.session_state:
    st.session_state.cal_year = date.today().year
if "cal_month" not in st.session_state:
    st.session_state.cal_month = date.today().month
if "selected_date" not in st.session_state:
    st.session_state.selected_date = date.today().strftime("%Y-%m-%d")

# ── 캘린더 HTML 생성 ───────────────────────────────────────────────
def render_calendar(year: int, month: int, diary: dict) -> str:
    today_str = date.today().strftime("%Y-%m-%d")
    weeks = calendar.monthcalendar(year, month)
    pol_colors = {"긍정": "#d4f4dd", "부정": "#fdd5d5", "중립": "#e8e8e8"}

    html = """
    <style>
    .cal { width:100%; border-collapse:collapse; font-family:sans-serif; }
    .cal th { background:#f5f5f5; text-align:center; padding:8px 0; font-size:13px; color:#555; }
    .cal td { text-align:center; padding:8px 4px; border:1px solid #eee;
              vertical-align:top; min-width:48px; cursor:default; }
    .cal .empty { background:#fafafa; }
    .cal .today { outline:2px solid #ff4b4b; outline-offset:-2px; }
    .day-num { font-size:12px; color:#888; margin-bottom:2px; }
    .day-emoji { font-size:20px; line-height:1.3; }
    .day-label { font-size:10px; color:#555; margin-top:1px; }
    </style>
    <table class="cal"><tr>
    """
    for h in ["월", "화", "수", "목", "금", "토", "일"]:
        html += f"<th>{h}</th>"
    html += "</tr>"

    for week in weeks:
        html += "<tr>"
        for day in week:
            if day == 0:
                html += '<td class="empty"></td>'
                continue
            ds = f"{year}-{month:02d}-{day:02d}"
            entry = diary.get(ds)
            is_today = " today" if ds == today_str else ""
            bg = f"background:{pol_colors.get(entry['polarity'], '#fff')};" if entry else ""
            html += f'<td style="{bg}" class="{is_today.strip()}">'
            html += f'<div class="day-num">{day}</div>'
            if entry:
                html += f'<div class="day-emoji">{entry["emoji"]}</div>'
                html += f'<div class="day-label">{entry["emotion"][:5]}</div>'
            else:
                html += '<div style="height:32px"></div>'
            html += "</td>"
        html += "</tr>"
    html += "</table>"
    return html


# ── 사이드바 ───────────────────────────────────────────────────────
with st.sidebar:
    st.title("📔 나의 감정일기")
    st.markdown("오늘 하루 어떤 감정을 느꼈나요?\n\n일기를 쓰듯 자유롭게 적어보세요.\nAI가 감정을 읽어드립니다.")
    st.divider()
    total = len(st.session_state.diary)
    if total:
        st.metric("기록된 날", f"{total}일")
        pol_list = [v["polarity"] for v in st.session_state.diary.values()]
        pos = pol_list.count("긍정")
        neg = pol_list.count("부정")
        st.caption(f"긍정 {pos}일 · 부정 {neg}일 · 중립 {total-pos-neg}일")
    st.divider()
    if st.button("일기 전체 초기화", use_container_width=True):
        st.session_state.diary = {}
        st.success("초기화되었습니다.")

st.title("📔 나의 감정일기")
st.caption("오늘의 감정을 기록하고 달력에서 돌아보세요")

tab1, tab2, tab3 = st.tabs(["오늘의 일기", "감정 달력", "감정 돌아보기"])

# ── Tab 1: 오늘의 일기 ─────────────────────────────────────────────
with tab1:
    today_str = date.today().strftime("%Y-%m-%d")
    today_label = date.today().strftime("%Y년 %m월 %d일")
    existing = st.session_state.diary.get(today_str)

    st.markdown(f"### {today_label}")

    if existing:
        st.success(f"{existing['emoji']} 오늘의 감정: **{existing['emotion']}** ({existing['score']*100:.1f}%)")
        st.caption(f"📝 {existing['text']}")
        if st.button("오늘 일기 다시 쓰기"):
            del st.session_state.diary[today_str]
            st.rerun()
    else:
        text_input = st.text_area(
            "오늘 있었던 일이나 감정을 자유롭게 적어보세요",
            placeholder="예: 오늘 소금빵을 먹었는데 너무 맛있었어. 작은 행복이 이런 거구나 싶었어.",
            height=150,
        )
        if st.button("감정 읽기", type="primary"):
            if not text_input.strip():
                st.warning("일기를 먼저 작성해주세요.")
            else:
                with st.spinner("감정을 읽는 중..."):
                    result = analyzer.analyze(text_input)

                if result.get("error"):
                    st.error(result["message"])
                else:
                    # 캘린더에 저장
                    st.session_state.diary[today_str] = {
                        "text": text_input.strip(),
                        "emotion": result["label"],
                        "emoji": result["emoji"],
                        "polarity": result["polarity"],
                        "score": result["score"],
                    }

                    col1, col2 = st.columns([1, 2])
                    with col1:
                        st.metric("지금 내 감정", f"{result['emoji']} {result['label']}")
                        st.metric("감정 강도", f"{result['score'] * 100:.1f}%")
                    with col2:
                        st.markdown("**감정 강도**")
                        st.progress(result["score"])

                    if result.get("chunked"):
                        with st.expander(f"문장별 감정 보기 ({result['chunk_count']}개 문장)"):
                            for i, cr in enumerate(result["chunk_results"], 1):
                                st.markdown(f"**{i}.** {cr['emoji']} {cr['label']} ({cr['score']*100:.1f}%)")
                                st.caption(cr["text"])

                    st.info("📅 감정 달력에 기록되었습니다.")

# ── Tab 2: 감정 달력 ───────────────────────────────────────────────
with tab2:
    # 월 네비게이션
    nav_col1, nav_col2, nav_col3 = st.columns([1, 2, 1])
    with nav_col1:
        if st.button("◀ 이전 달"):
            d = date(st.session_state.cal_year, st.session_state.cal_month, 1) - timedelta(days=1)
            st.session_state.cal_year = d.year
            st.session_state.cal_month = d.month
            st.rerun()
    with nav_col2:
        st.markdown(
            f"<h3 style='text-align:center;margin:0'>"
            f"{st.session_state.cal_year}년 {st.session_state.cal_month}월</h3>",
            unsafe_allow_html=True,
        )
    with nav_col3:
        if st.button("다음 달 ▶"):
            d = date(st.session_state.cal_year, st.session_state.cal_month, 28) + timedelta(days=4)
            st.session_state.cal_year = d.year
            st.session_state.cal_month = d.month
            st.rerun()

    # 캘린더 렌더링
    st.markdown(
        render_calendar(st.session_state.cal_year, st.session_state.cal_month, st.session_state.diary),
        unsafe_allow_html=True,
    )

    st.divider()

    # 날짜 선택 → 일기 보기 / 작성
    st.markdown("#### 날짜를 선택해 일기를 보거나 추가하세요")
    selected = st.date_input("날짜 선택", value=date.today(), label_visibility="collapsed")
    selected_str = selected.strftime("%Y-%m-%d")
    selected_label = selected.strftime("%Y년 %m월 %d일")
    entry = st.session_state.diary.get(selected_str)

    if entry:
        st.markdown(f"**{selected_label}** — {entry['emoji']} {entry['emotion']} ({entry['score']*100:.1f}%)")
        st.markdown(f"> {entry['text']}")
        if st.button("이 날 일기 삭제", key="del_entry"):
            del st.session_state.diary[selected_str]
            st.rerun()
    else:
        st.markdown(f"**{selected_label}** — 기록 없음")
        new_text = st.text_area("이 날의 일기를 추가하세요", height=100, key="retro_input",
                                placeholder="그날 있었던 일이나 감정을 적어보세요.")
        if st.button("저장하기", key="retro_save"):
            if new_text.strip():
                with st.spinner("감정을 읽는 중..."):
                    result = analyzer.analyze(new_text)
                if not result.get("error"):
                    st.session_state.diary[selected_str] = {
                        "text": new_text.strip(),
                        "emotion": result["label"],
                        "emoji": result["emoji"],
                        "polarity": result["polarity"],
                        "score": result["score"],
                    }
                    st.rerun()

# ── Tab 3: 감정 돌아보기 ──────────────────────────────────────────
with tab3:
    if not st.session_state.diary:
        st.info("아직 기록된 일기가 없어요. 오늘의 감정을 먼저 적어보세요.")
    else:
        rows = [
            {
                "날짜": k,
                "일기 내용": v["text"],
                "감정": f"{v['emoji']} {v['emotion']}",
                "강도": f"{v['score']*100:.1f}%",
                "_polarity": v["polarity"],
            }
            for k, v in sorted(st.session_state.diary.items(), reverse=True)
        ]
        df = pd.DataFrame(rows)

        col1, col2 = st.columns([1, 1])
        with col1:
            st.markdown("**나의 감정 기록**")
            st.dataframe(df[["날짜", "일기 내용", "감정", "강도"]], use_container_width=True, hide_index=True)

        with col2:
            st.markdown("**감정 분포**")
            counts = df["_polarity"].value_counts().reset_index()
            counts.columns = ["극성", "건수"]
            fig = px.bar(counts, x="극성", y="건수", color="극성",
                         color_discrete_map={"긍정": "#2ca02c", "중립": "#7f7f7f", "부정": "#d62728"},
                         text="건수")
            fig.update_layout(showlegend=False, margin=dict(t=20, b=20))
            st.plotly_chart(fig, use_container_width=True)

        csv_bytes = df[["날짜", "일기 내용", "감정", "강도"]].to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="일기 내보내기 (CSV)",
            data=csv_bytes,
            file_name=f"감정일기_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )
