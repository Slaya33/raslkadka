import streamlit as st
import pandas as pd
from io import BytesIO
import xlsxwriter
from datetime import datetime, timedelta

# Заголовок
st.set_page_config(
    page_title="Походная раскладка",
    page_icon="🏔️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- КРАСИВЫЙ БАННЕР ---
st.markdown("""
<div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
            padding: 40px; border-radius: 15px; text-align: center; margin-bottom: 30px;
            box-shadow: 0 8px 16px rgba(0,0,0,0.2);">
    <h1 style="color: white; margin: 0; font-size: 48px; text-shadow: 2px 2px 4px rgba(0,0,0,0.3);">
        🏔️ Походная раскладка
    </h1>
    <p style="color: white; margin: 15px 0 0 0; font-size: 20px; opacity: 0.95;">
        Автоматический расчёт продуктов для вашего похода
    </p>
</div>
""", unsafe_allow_html=True)

# --- Боковая панель ---
with st.sidebar:
    st.header("⚙️ Параметры похода")
    people = st.number_input("Количество участников", min_value=1, value=5, step=1)
    days = st.number_input("Количество дней", min_value=1, value=10, step=1)
    start_date = st.date_input("Дата начала похода", value=datetime.now())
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

def get_cereal_for_day(day_num, cereals_list):
    index = (day_num - 1) % len(cereals_list)
    return cereals_list[index]

# --- ГЕНЕРАЦИЯ РАСКЛАДКИ ---
daily_data = {}
for day in range(1, days + 1):
    breakfast = get_cereal_for_day(day, breakfast_cereals)
    dinner = get_cereal_for_day(day, dinner_cereals)
    
    daily_data[day] = {
        'Завтрак': [], 'Обед': [], 'Ужин': [], 'Перекус': []
    }
    
    daily_data[day]['Завтрак'].append({
        'Продукт': breakfast[0],
        'На_1_ч': breakfast[1],
        'Всего': round(breakfast[1] * people * season_coef)
    })
    
    for item in snack_base:
        daily_data[day]['Перекус'].append({
            'Продукт': item[0],
            'На_1_ч': item[1],
            'Всего': round(item[1] * people * season_coef)
        })
    
    daily_data[day]['Ужин'].append({
        'Продукт': dinner[0],
        'На_1_ч': dinner[1],
        'Всего': round(dinner[1] * people * season_coef)
    })
    
    for item in dinner_addons:
        daily_data[day]['Ужин'].append({
            'Продукт': item[0],
            'На_1_ч': item[1],
            'Всего': round(item[1] * people * season_coef)
        })
    
    for item in drinks_base:
        daily_data[day]['Завтрак'].append({
            'Продукт': item[0],
            'На_1_ч': item[1],
            'Всего': round(item[1] * people * season_coef)
        })

# Собираем все уникальные продукты по приёмам пищи
all_products = {'Завтрак': [], 'Обед': [], 'Ужин': [], 'Перекус': []}
for day in range(1, days + 1):
    for meal in ['Завтрак', 'Обед', 'Ужин', 'Перекус']:
        for item in daily_data[day][meal]:
            if item['Продукт'] not in all_products[meal]:
                all_products[meal].append(item['Продукт'])

# Плоская таблица для отображения на сайте
flat_data = []
for day in range(1, days + 1):
    for meal in ['Завтрак', 'Перекус', 'Ужин']:
        for item in daily_data[day][meal]:
            flat_data.append({
                "День": day,
                "Приём пищи": meal,
                "Продукт": item['Продукт'],
                "Вес_на_человека_г": item['На_1_ч'],
                "Общий_вес_г": item['Всего'],
            })

df = pd.DataFrame(flat_data)
df["Всего_ккал"] = (df["Общий_вес_г"] * 350 / 100).round(0).astype(int)  # упрощённый расчёт ккал

# --- ИТОГИ ---
total_weight = df["Общий_вес_г"].sum()
total_calories = df["Всего_ккал"].sum()
weight_per_person = total_weight / people if people > 0 else 0
cal_per_person_per_day = total_calories / (people * days) if people * days > 0 else 0

# --- КРАСИВЫЕ КАРТОЧКИ ---
st.markdown("""
<style>
.metric-card {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    padding: 25px;
    border-radius: 12px;
    color: white;
    text-align: center;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    transition: transform 0.2s;
}
.metric-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 6px 16px rgba(0,0,0,0.2);
}
.metric-value {
    font-size: 36px;
    font-weight: bold;
    margin: 10px 0;
    text-shadow: 1px 1px 2px rgba(0,0,0,0.2);
}
.metric-label {
    font-size: 14px;
    opacity: 0.9;
    text-transform: uppercase;
    letter-spacing: 1px;
}
</style>
""", unsafe_allow_html=True)

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">📦 Общий вес</div>
        <div class="metric-value">{total_weight/1000:.1f} кг</div>
        <div class="metric-label">{total_weight} г</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">🎒 На человека</div>
        <div class="metric-value">{weight_per_person/1000:.1f} кг</div>
        <div class="metric-label">{weight_per_person:.0f} г</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">🔥 Всего ккал</div>
        <div class="metric-value">{total_calories}</div>
        <div class="metric-label">килокалорий</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">⚡ Ккал/чел/день</div>
        <div class="metric-value">{cal_per_person_per_day:.0f}</div>
        <div class="metric-label">среднее</div>
    </div>
    """, unsafe_allow_html=True)

# --- РАЗДЕЛИТЕЛЬ ---
st.markdown("""
<hr style="
    border: 0;
    height: 3px;
    background: linear-gradient(to right, #667eea, #764ba2);
    margin: 40px 0;
    border-radius: 2px;
">
""", unsafe_allow_html=True)

# --- ДВЕ ВКЛАДКИ ---
tab1, tab2 = st.tabs(["📅 Раскладка по дням", "🛒 Список покупок"])

with tab1:
    st.subheader("📅 Раскладка по дням")
    for day in range(1, days + 1):
        with st.expander(f"**День {day}** ({(start_date + timedelta(days=day-1)).strftime('%d.%m.%Y')})", expanded=(day == 1)):
            day_df = df[df["День"] == day][["Приём пищи", "Продукт", "Вес_на_человека_г", "Общий_вес_г", "Всего_ккал"]]
            day_df.columns = ["Приём пищи", "Продукт", "Вес на человека (г)", "Вес на группу (г)", "Ккал"]
            st.dataframe(day_df.reset_index(drop=True), use_container_width=True, hide_index=True)
            
            day_weight = day_df["Вес на группу (г)"].sum()
            day_calories = day_df["Ккал"].sum()
            st.caption(f"💪 Вес на день: {day_weight} г | 🔥 Ккал: {day_calories}")

with tab2:
    st.subheader("🛒 Список покупок (на весь поход)")
    shopping_list = df.groupby("Продукт").agg({
        "Общий_вес_г": "sum",
        "Всего_ккал": "sum"
    }).reset_index()
    shopping_list.columns = ["Продукт", "Общий вес (г)", "Всего ккал"]
    shopping_list = shopping_list.sort_values("Общий вес (г)", ascending=False)
    st.dataframe(shopping_list, use_container_width=True, hide_index=True)
    
    total_shopping_weight = shopping_list["Общий вес (г)"].sum()
    st.markdown(f"""
    <div style="background: #E8F5E9; padding: 20px; border-radius: 10px; margin-top: 20px; border-left: 5px solid #4CAF50;">
        <h3 style="margin: 0; color: #2E7D32;">📦 Итого к закупке: {total_shopping_weight/1000:.1f} кг</h3>
        <p style="margin: 10px 0 0 0; color: #558B2F;">({total_shopping_weight} г)</p>
    </div>
    """, unsafe_allow_html=True)

# --- ГРАФИКИ ---
st.markdown("""
<hr style="
    border: 0;
    height: 3px;
    background: linear-gradient(to right, #667eea, #764ba2);
    margin: 40px 0;
    border-radius: 2px;
">
""", unsafe_allow_html=True)

st.subheader("📊 Анализ раскладки")

col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    st.markdown("**🍽️ Распределение веса по приёмам пищи**")
    meal_summary = df.groupby("Приём пищи")["Общий_вес_г"].sum().reset_index()
    st.bar_chart(meal_summary.set_index("Приём пищи"))

with col_chart2:
    st.markdown("**📈 Вес еды по дням**")
    daily_weight = df.groupby("День")["Общий_вес_г"].sum().reset_index()
    st.line_chart(daily_weight.set_index("День"))

st.markdown("**🏆 Топ-5 самых тяжёлых продуктов**")
top5 = shopping_list.head(5)
st.bar_chart(top5.set_index("Продукт")["Общий вес (г)"])

# --- ЭКСПОРТ В EXCEL ---
st.markdown("""
<hr style="
    border: 0;
    height: 3px;
    background: linear-gradient(to right, #667eea, #764ba2);
    margin: 40px 0;
    border-radius: 2px;
">
""", unsafe_allow_html=True)

def create_excel_like_screenshot():
    """Создаёт Excel файл в формате как на скриншоте (через xlsxwriter)"""
    output = BytesIO()
    workbook = xlsxwriter.Workbook(output)
    worksheet = workbook.add_worksheet('Раскладка')
    
    # --- ФОРМАТЫ ---
    header_format = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 11,
        'bold': True,
        'bg_color': '#B4C7E7',
        'border': 1,
        'align': 'center',
        'valign': 'vcenter',
        'text_wrap': True
    })
    
    meal_format = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 11,
        'bold': True,
        'bg_color': '#D9E2F3',
        'border': 1,
        'align': 'center',
        'valign': 'vcenter',
        'text_wrap': True
    })
    
    total_format = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 11,
        'bold': True,
        'bg_color': '#E2EFDA',
        'border': 1,
        'align': 'center',
        'valign': 'vcenter'
    })
    
    cell_format = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 10,
        'border': 1,
        'align': 'center',
        'valign': 'vcenter',
        'num_format': '0'
    })
    
    product_format = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 10,
        'border': 1,
        'align': 'left',
        'valign': 'vcenter',
        'text_wrap': True
    })
    
    empty_format = workbook.add_format({
        'border': 1
    })
    
    # --- СТРОКА 0: "Дата" + "День 1", "День 2", ... ---
    worksheet.write(0, 0, "Дата", header_format)
    worksheet.set_column(0, 0, 20)
    
    for day in range(1, days + 1):
        col_start = 1 + (day - 1) * 2
        col_end = col_start + 1
        worksheet.merge_range(0, col_start, 0, col_end, f"День {day}", header_format)
        worksheet.set_column(col_start, col_start, 10)
        worksheet.set_column(col_end, col_end, 12)
    
    # --- СТРОКА 1: даты ---
    months_ru = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
                 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
    
    worksheet.write(1, 0, "", header_format)
    for day in range(1, days + 1):
        col_start = 1 + (day - 1) * 2
        col_end = col_start + 1
        date_obj = start_date + timedelta(days=day-1)
        date_str = f"{date_obj.day} {months_ru[date_obj.month - 1]}"
        worksheet.merge_range(1, col_start, 1, col_end, date_str, header_format)
    
    # --- СТРОКА 2: "На 1 ч" и "Всего" ---
    worksheet.write(2, 0, "", header_format)
    for day in range(1, days + 1):
        col_start = 1 + (day - 1) * 2
        col_end = col_start + 1
        worksheet.write(2, col_start, "На 1 ч", header_format)
        worksheet.write(2, col_end, "Всего", header_format)
    
    # --- ДАННЫЕ ПО ПРИЁМАМ ПИЩИ ---
    current_row = 3
    meals_order = ['Завтрак', 'Обед', 'Ужин', 'Перекус']
    
    for meal in meals_order:
        products = all_products[meal]
        if not products:
            continue
        
        meal_start_row = current_row
        meal_end_row = current_row + len(products) - 1
        
        if len(products) > 1:
            worksheet.merge_range(meal_start_row, 0, meal_end_row, 0, meal, meal_format)
        else:
            worksheet.write(meal_start_row, 0, meal, meal_format)
        
        for i, product in enumerate(products):
            row = current_row + i
            worksheet.write(row, 0, product, product_format)
            
            for day in range(1, days + 1):
                col_start = 1 + (day - 1) * 2
                col_end = col_start + 1
                
                na_1_ch = 0
                vsegо = 0
                for item in daily_data[day][meal]:
                    if item['Продукт'] == product:
                        na_1_ch = item['На_1_ч']
                        vsegо = item['Всего']
                        break
                
                if na_1_ch > 0:
                    worksheet.write(row, col_start, na_1_ch, cell_format)
                else:
                    worksheet.write(row, col_start, "", empty_format)
                
                if vsegо > 0:
                    worksheet.write(row, col_end, vsegо, cell_format)
                else:
                    worksheet.write(row, col_end, "", empty_format)
        
        current_row = meal_end_row + 1
    
    # --- СТРОКА "ИТОГО" ---
    total_row = current_row
    worksheet.write(total_row, 0, "Итого", total_format)
    
    for day in range(1, days + 1):
        col_start = 1 + (day - 1) * 2
        col_end = col_start + 1
        
        day_total_na = 0
        day_total_vs = 0
        for meal in meals_order:
            for item in daily_data[day][meal]:
                day_total_na += item['На_1_ч']
                day_total_vs += item['Всего']
        
        worksheet.write(total_row, col_start, day_total_na, total_format)
        worksheet.write(total_row, col_end, day_total_vs, total_format)
    
    # --- ВКЛАДКА 2: СПИСОК ПОКУПОК ---
    ws2 = workbook.add_worksheet('Список покупок')
    
    header_fmt2 = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 12,
        'bold': True,
        'bg_color': '#B4C7E7',
        'border': 1,
        'align': 'center'
    })
    cell_fmt2 = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 11,
        'border': 1,
        'align': 'left'
    })
    num_fmt2 = workbook.add_format({
        'font_name': 'Arial',
        'font_size': 11,
        'border': 1,
        'align': 'center',
        'num_format': '0'
    })
    
    ws2.write(0, 0, "Продукт", header_fmt2)
    ws2.write(0, 1, "Общий вес (г)", header_fmt2)
    ws2.set_column(0, 0, 30)
    ws2.set_column(1, 1, 15)
    
    shopping_data = df.groupby("Продукт")["Общий_вес_г"].sum().reset_index()
    shopping_data = shopping_data.sort_values("Общий_вес_г", ascending=False)
    
    for i, row_data in shopping_data.iterrows():
        row_idx = i + 1
        ws2.write(row_idx, 0, row_data["Продукт"], cell_fmt2)
        ws2.write(row_idx, 1, row_data["Общий_вес_г"], num_fmt2)
    
    workbook.close()
    output.seek(0)
    return output.getvalue()
