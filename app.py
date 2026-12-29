st.set_page_config(
    page_title="Походная раскладка",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="expanded"
)
# Красивый разделитель
st.markdown("""
<hr style="
    border: 0;
    height: 2px;
    background: linear-gradient(to right, #667eea, #764ba2);
    margin: 30px 0;
">
""", unsafe_allow_html=True)
import streamlit as st
import pandas as pd
from io import BytesIO

# Заголовок
st.set_page_config(page_title="Походная раскладка", page_icon="🏔️", layout="wide")
st.title("🏔️ Походная раскладка по дням")

# --- Боковая панель ---
with st.sidebar:
    st.header("⚙️ Параметры похода")
    people = st.number_input("Количество участников", min_value=1, value=5, step=1)
    days = st.number_input("Количество дней", min_value=1, value=7, step=1)
    
    season = st.selectbox("Сезон", ["Лето", "Межсезонье", "Зима"])
    season_coef = {"Лето": 1.0, "Межсезонье": 1.15, "Зима": 1.35}[season]

# --- БАЗЫ ПРОДУКТОВ ---
breakfast_cereals = [
    ("Овсянка с изюмом", 80, 350),
    ("Пшённая каша", 80, 340),
    ("Манка", 70, 330),
    ("Рисовая каша", 80, 340),
    ("Гречневая каша", 80, 330),
]

dinner_cereals = [
    ("Гречка", 100, 340),
    ("Рис", 100, 340),
    ("Макароны", 100, 350),
    ("Перловка", 100, 330),
    ("Чечевица", 90, 320),
]

snack_base = [
    ("Колбаса сыровяленая", 40, 450),
    ("Сыр твёрдый", 40, 380),
    ("Хлебцы", 50, 360),
    ("Шоколад", 20, 550),
    ("Орехи/сухофрукты", 40, 550),
]

drinks_base = [
    ("Чай", 5, 150),
    ("Кофе", 5, 250),
    ("Сахар в чай", 25, 400),
]

dinner_addons = [
    ("Тушёнка/сублимясо", 100, 250),
    ("Масло подсолнечное", 15, 900),
    ("Лук/чеснок сушёные", 5, 300),
    ("Соль/специи", 5, 50),
]

# --- ФУНКЦИЯ ЧЕРЕДОВАНИЯ ---
def get_cereal_for_day(day_num, cereals_list):
    index = (day_num - 1) % len(cereals_list)
    return cereals_list[index]

# --- ГЕНЕРАЦИЯ РАСКЛАДКИ ПО ДНЯМ ---
daily_plan = []

for day in range(1, days + 1):
    breakfast = get_cereal_for_day(day, breakfast_cereals)
    dinner = get_cereal_for_day(day, dinner_cereals)
    
    # Завтрак
    daily_plan.append({
        "День": day,
        "Приём пищи": "Завтрак",
        "Продукт": breakfast[0],
        "Вес_на_человека_г": breakfast[1],
        "Общий_вес_г": round(breakfast[1] * people * season_coef),
        "Ккал_на_100г": breakfast[2],
    })
    
    # Перекус
    for item in snack_base:
        daily_plan.append({
            "День": day,
            "Приём пищи": "Перекус",
            "Продукт": item[0],
            "Вес_на_человека_г": item[1],
            "Общий_вес_г": round(item[1] * people * season_coef),
            "Ккал_на_100г": item[2],
        })
    
    # Ужин
    daily_plan.append({
        "День": day,
        "Приём пищи": "Ужин",
        "Продукт": dinner[0],
        "Вес_на_человека_г": dinner[1],
        "Общий_вес_г": round(dinner[1] * people * season_coef),
        "Ккал_на_100г": dinner[2],
    })
    
    # Добавки к ужину
    for item in dinner_addons:
        daily_plan.append({
            "День": day,
            "Приём пищи": "Ужин",
            "Продукт": item[0],
            "Вес_на_человека_г": item[1],
            "Общий_вес_г": round(item[1] * people * season_coef),
            "Ккал_на_100г": item[2],
        })
    
    # Напитки
    for item in drinks_base:
        daily_plan.append({
            "День": day,
            "Приём пищи": "Напитки",
            "Продукт": item[0],
            "Вес_на_человека_г": item[1],
            "Общий_вес_г": round(item[1] * people * season_coef),
            "Ккал_на_100г": item[2],
        })

# --- ПРЕВРАЩАЕМ В ТАБЛИЦУ ---
df = pd.DataFrame(daily_plan)
df["Всего_ккал"] = (df["Общий_вес_г"] * df["Ккал_на_100г"] / 100).round(0).astype(int)

# --- ИТОГИ ---
total_weight = df["Общий_вес_г"].sum()
total_calories = df["Всего_ккал"].sum()
weight_per_person = total_weight / people if people > 0 else 0
cal_per_person_per_day = total_calories / (people * days) if people * days > 0 else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Общий вес еды", f"{total_weight} г", f"{total_weight/1000:.1f} кг")
col2.metric("На 1 человека", f"{weight_per_person:.0f} г", f"{weight_per_person/1000:.1f} кг")
col3.metric("Всего ккал", f"{total_calories}")
col4.metric("Ккал на чел/день", f"{cal_per_person_per_day:.0f}")

st.markdown("---")

# --- ДВЕ ВКЛАДКИ ---
tab1, tab2 = st.tabs(["📅 Раскладка по дням", "🛒 Список покупок"])

# === ВКЛАДКА 1: РАСКЛАДКА ПО ДНЯМ ===
with tab1:
    st.subheader("📅 Раскладка по дням")
    
    for day in range(1, days + 1):
        with st.expander(f"**День {day}**", expanded=(day == 1)):
            day_df = df[df["День"] == day][["Приём пищи", "Продукт", "Вес_на_человека_г", "Общий_вес_г", "Всего_ккал"]]
            day_df.columns = ["Приём пищи", "Продукт", "Вес на человека (г)", "Вес на группу (г)", "Ккал"]
            st.dataframe(day_df.reset_index(drop=True), use_container_width=True, hide_index=True)
            
            day_weight = day_df["Вес на группу (г)"].sum()
            day_calories = day_df["Ккал"].sum()
            st.caption(f"Вес на день: {day_weight} г | Ккал: {day_calories}")

# === ВКЛАДКА 2: СПИСОК ПОКУПОК ===
with tab2:
    st.subheader("🛒 Список покупок (на весь поход)")
    
    # Группируем все продукты и суммируем
    shopping_list = df.groupby("Продукт").agg({
        "Общий_вес_г": "sum",
        "Всего_ккал": "sum"
    }).reset_index()
    
    shopping_list.columns = ["Продукт", "Общий вес (г)", "Всего ккал"]
    shopping_list = shopping_list.sort_values("Общий вес (г)", ascending=False)
    
    st.dataframe(shopping_list, use_container_width=True, hide_index=True)
    
    total_shopping_weight = shopping_list["Общий вес (г)"].sum()
    st.markdown(f"**Итого к закупке: {total_shopping_weight} г ({total_shopping_weight/1000:.1f} кг)**")

# --- ЭКСПОРТ В EXCEL ---
st.markdown("---")

# Создаём Excel файл с двумя вкладками
output = BytesIO()
with pd.ExcelWriter(output, engine='openpyxl') as writer:
    # Вкладка 1: Раскладка по дням
    df_export = df[["День", "Приём пищи", "Продукт", "Вес_на_человека_г", "Общий_вес_г", "Всего_ккал"]].copy()
    df_export.columns = ["День", "Приём пищи", "Продукт", "Вес на человека (г)", "Вес на группу (г)", "Ккал"]
    df_export.to_excel(writer, sheet_name='Раскладка по дням', index=False)
    
    # Вкладка 2: Список покупок
    shopping_list.to_excel(writer, sheet_name='Список покупок', index=False)

excel_data = output.getvalue()

st.download_button(
    "📥 Скачать раскладку в Excel",
    excel_data,
    f"raskladka_{people}chel_{days}dnei.xlsx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.caption(f"🏔️ Режим: {season} | Расчёт на {people} чел. × {days} дн.")
