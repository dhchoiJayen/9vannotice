from flask import Flask, render_template, request
from datetime import datetime
import requests
import re

app = Flask(__name__)

# ===============================
# NEIS API 설정
# ===============================

API_KEY = "412dd6061e3245d79ca429680877341a"

ATPT_OFCDC_SC_CODE = "J10"      # 경기도교육청
SD_SCHUL_CODE = "7530849"       # 예당고등학교

MEAL_URL = "https://open.neis.go.kr/hub/mealServiceDietInfo"
TIMETABLE_URL = "https://open.neis.go.kr/hub/hisTimetable"

# ===============================
# 영양소 분석 함수
# ===============================

def analyze_nutrition(ntr_info):

    def get_value(name):

        pattern = rf"{name}.*?:\s*([\d\.]+)"
        match = re.search(pattern, ntr_info)

        if match:
            return float(match.group(1))

        return 0

    protein = get_value("단백질")
    calcium = get_value("칼슘")
    vitamin = get_value("비타민C")
    carb = get_value("탄수화물")

    score = 0
    analysis = []

    if protein >= 35:
        score += 25
        analysis.append("🥩 단백질이 풍부하여 오후 수업과 집중력 유지에 도움이 됩니다.")

    if calcium >= 700:
        score += 25
        analysis.append("🦴 칼슘이 풍부하여 장시간 공부하는 학생에게 좋습니다.")

    if vitamin >= 20:
        score += 25
        analysis.append("🍊 비타민 C가 풍부하여 피로 회복과 면역력 유지에 도움이 됩니다.")

    if carb >= 100:
        score += 25
        analysis.append("🍚 충분한 탄수화물로 두뇌 활동에 필요한 에너지를 공급합니다.")
        # ===============================
    # 영양 점수에 따른 평가
    # ===============================

    if score >= 90:
        rating = "★★★★★"
        recommend = "💯 오늘은 급식을 꼭 먹는 것을 추천합니다!"
    elif score >= 70:
        rating = "★★★★☆"
        recommend = "😊 영양 균형이 좋은 식단입니다."
    elif score >= 50:
        rating = "★★★☆☆"
        recommend = "🙂 가능하면 급식을 먹는 것이 좋습니다."
    else:
        rating = "★★☆☆☆"
        recommend = "🥗 부족한 영양소는 다른 식사에서 보충하세요."

    # ===============================
    # 인기 메뉴 분석
    # ===============================

    popular_foods = [
        "치킨", "돈까스", "돈카츠", "불고기",
        "삼겹살", "떡볶이", "마라", "햄버거",
        "피자", "탕수육", "제육", "스파게티",
        "라면", "짜장", "짬뽕", "카레"
    ]

    popular_message = ""

    for food in popular_foods:
        if food in ntr_info:
            popular_message = f"🎉 오늘은 '{food}' 메뉴가 포함되어 있습니다! 친구들과 맛있게 먹어요."
            break

    if popular_message == "":
        popular_message = "🍽️ 오늘도 균형 잡힌 식사를 통해 건강을 챙겨보세요."

    return rating, recommend, analysis


    # ===============================
    # Flask 메인 페이지
    # ===============================

@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":
        selected_date = request.form["date"]
        today = datetime.strptime(selected_date, "%Y-%m-%d")
    else:
        today = datetime.now()
        selected_date = today.strftime("%Y-%m-%d")

    weekdays = [
        "월요일", "화요일", "수요일",
        "목요일", "금요일", "토요일", "일요일"
    ]

    today_string = (
        f"{today.year}년 "
        f"{today.month}월 "
        f"{today.day}일 "
        f"({weekdays[today.weekday()]})"
    )
        # ===============================
    # 기본값
    # ===============================

    meal = "급식 정보가 없습니다."
    timetable = []

    rating = "☆☆☆☆☆"
    recommend = "영양 정보를 불러오지 못했습니다."
    analysis = ["급식 정보가 없습니다."]

    popular_message = ""

    # ===============================
    # 시간표 조회
    # ===============================

    timetable_params = {
        "KEY": API_KEY,
        "Type": "json",
        "ATPT_OFCDC_SC_CODE": ATPT_OFCDC_SC_CODE,
        "SD_SCHUL_CODE": SD_SCHUL_CODE,
        "GRADE": "3",
        "CLASS_NM": "9",
        "ALL_TI_YMD": today.strftime("%Y%m%d")
    }

    try:

        response = requests.get(TIMETABLE_URL, params=timetable_params)

        data = response.json()

        rows = data["hisTimetable"][1]["row"]

        for row in rows:

            timetable.append(
                f'{row["PERIO"]}교시 : {row["ITRT_CNTNT"]}'
            )

    except Exception as e:

        print("시간표 오류 :", e)

        timetable = [
            "시간표가 없습니다."
        ]

    # ===============================
    # 급식 조회
    # ===============================

    meal_params = {
        "KEY": API_KEY,
        "Type": "json",
        "ATPT_OFCDC_SC_CODE": ATPT_OFCDC_SC_CODE,
        "SD_SCHUL_CODE": SD_SCHUL_CODE,
        "MLSV_YMD": today.strftime("%Y%m%d")
    }

    try:

        response = requests.get(MEAL_URL, params=meal_params)

        data = response.json()

        meal = data["mealServiceDietInfo"][1]["row"][0]["DDISH_NM"]

        meal = meal.replace("<br/>", "<br>")

        nutrition = data["mealServiceDietInfo"][1]["row"][0]["NTR_INFO"]

        nutrition = nutrition.replace("<br/>", "\n")

        rating, recommend, analysis = analyze_nutrition(nutrition)

        # 학생들이 좋아하는 메뉴 분석

        favorite_foods = [
            "치킨",
            "돈까스",
            "돈카츠",
            "제육",
            "삼겹살",
            "불고기",
            "떡볶이",
            "마라",
            "햄버거",
            "피자",
            "카레"
        ]

        for food in favorite_foods:

            if food in meal:

                popular_message = f"🎉 오늘은 '{food}' 메뉴가 나오는 날입니다! 급식 먹으러 가자!"

                break

        if popular_message == "":

            popular_message = "🍚 오늘도 균형 잡힌 식사를 통해 건강을 챙겨보세요."

    except Exception as e:

        print("급식 오류 :", e)

        meal = "급식 정보가 없습니다."
            # ===============================
    # 시험 D-Day 계산
    # ===============================

    exam_day = datetime(2026, 11, 18)

    days_left = (exam_day - today).days

    if days_left > 0:
        d_day = f"D-{days_left}"
    elif days_left == 0:
        d_day = "D-DAY"
    else:
        d_day = f"D+{-days_left}"

    # ===============================
    # 요일별 슬로건
    # ===============================

    slogans = {
        0: "💪 월요일! 한 주의 시작입니다. 아침도 점심도 꼭 챙겨 먹어요!",
        1: "📖 화요일! 꾸준함이 실력을 만듭니다. 급식도 공부의 일부입니다.",
        2: "🍚 수요일! 체력이 집중력을 만듭니다. 오늘 급식은 꼭 먹어요!",
        3: "🔥 목요일! 시험이 가까워질수록 건강이 경쟁력입니다.",
        4: "🎉 금요일! 이번 주도 수고했어요. 맛있는 급식으로 마무리해요!",
        5: "😄 토요일! 휴식도 공부만큼 중요합니다.",
        6: "☀️ 일요일! 내일을 위해 충분히 쉬고 식사도 규칙적으로!"
    }

    today_slogan = slogans[today.weekday()]

    # ===============================
    # 시험기간 특별 메시지
    # ===============================

    exam_message = ""

    if 0 <= days_left <= 30:
        exam_message = (
            "📚 시험이 얼마 남지 않았습니다! "
            "공복 상태에서는 집중력이 떨어질 수 있으니 "
            "오늘 급식도 꼭 먹고 공부하세요."
        )

    # ===============================
    # 화면 출력
    # ===============================

    return render_template(
        "index.html",

        today=today_string,
        selected_date=selected_date,

        meal=meal,
        timetable=timetable,

        rating=rating,
        recommend=recommend,
        analysis=analysis,

        popular_message=popular_message,

        d_day=d_day,
        exam_message=exam_message,

        today_slogan=today_slogan
    )


if __name__ == "__main__":
    app.run(debug=True)