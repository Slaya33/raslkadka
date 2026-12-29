import streamlit as st
import pandas as pd
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill, numbers
from openpyxl.utils import get_column_letter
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
    <h1 style="color: white; margin: 0; font-size: 48px;">🏔️ Походная раскладка</h1>
    <p style="color: white; margin: 15px 0 0 0; font-size: 20px;">Автоматический расчёт продуктов</p>
</div>
""", unsafe_allow_html=True)

# --- Боковая панель ---
with st.sidebar:
    st.header("⚙️ Параметры похода")
    people = st.number_input("Количество участников", min_value=1, value=5, step=1)
    days = st.number_input("Количество дней", min_value=1, value=10, step=1)
    
    # Дата начала похода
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

# --- ФУНКЦИЯ ЧЕРЕДОВАНИЯ ---
def get_cereal_for_day(day_num, cereals_list):
    index = (day_num - 1) % len(cereals_list)
    return cereals_list[index]

# --- ГЕНЕРАЦИЯ РАСКЛАДКИ ПО ДНЯМ ---
# Структура: {день: {приём_пищи: [(продукт, на_1_чел, всего)]}}
daily_data = {}

for day in range(1, days + 1):
    breakfast = get_cereal_for_day(day, breakfast_cereals)
    dinner = get_cereal_for_day(day, dinner_cereals)
    
    daily_data[day] = {
        'Завтрак': [],
        'Обед': [],
        'Ужин': [],
        'Перекус': []
    }
    
    # Завтрак
    daily_data[day]['Завтрак'].append({
        'Продукт': breakfast[0],
        'На_1_ч': breakfast[1],
        'Всего': round(breakfast[1] * people * season_coef)
    })
    
    # Перекус (в Excel показываем как отдельный блок)
    for item in snack_base:
        daily_data[day]['Перекус'].append({
            'Продукт': item[0],
            'На_1_ч': item[1],
            'Всего': round(item[1] * people * season_coef)
        })
    
    # Ужин
    daily_data[day]['Ужин'].append({
        'Продукт': dinner[0],
        'На_1_ч': dinner[1],
        'Всего': round(dinner[1] * people * season_coef)
    })
    
    # Добавки к ужину
    for item in dinner_addons:
        daily_data[day]['Ужин'].append({
            'Продукт': item[0],
            'На_1_ч': item[1],
            'Всего': round(item[1] * people * season_coef)
        })
    
    # Напитки (добавляем к завтраку)
    for item in drinks_base:
        daily_data[day]['Завтрак'].append({
            'Продукт': item[0],
            'На_1_ч': item[1],
            'Всего': round(item[1] * people * season_coef)
        })

# --- СОБИРАЕМ ВСЕ УНИКАЛЬНЫЕ ПРОДУКТЫ ПО ПРИЁМАМ ПИЩИ ---
# Чтобы в Excel все дни имели одинаковый набор строк
all_products = {'Завтрак': [], 'Обед': [], 'Ужин': [], 'Перекус': []}

for day in range(1, days + 1):
    for meal in ['Завтрак', 'Обед', 'Ужин', 'Перекус']:
        for item in daily_data[day][meal]:
            if item['Продукт'] not in all_products[meal]:
                all_products[meal].append(item['Продукт'])

# --- ПРЕВРАЩАЕМ В ТАБЛИЦУ ДЛЯ ОТОБРАЖЕНИЯ ---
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

# --- ИТОГИ ---
total_weight = df["Общий_вес_г"].sum()
weight_per_person = total_weight / people if people > 0 else 0

col1, col2 = st.columns(2)
col1.metric("📦 Общий вес", f"{total_weight/1000:.1f} кг")
col2.metric("🎒 На человека", f"{weight_per_person/1000:.1f} кг")

st.markdown("---")

# --- ВКЛАДКИ ---
tab1, tab2 = st.tabs(["📅 Раскладка по дням", "🛒 Список покупок"])

with tab1:
    st.subheader("📅 Раскладка по дням")
    for day in range(1, days + 1):
        with st.expander(f"**День {day}** ({(start_date + timedelta(days=day-1)).strftime('%d.%m.%Y')})", expanded=(day == 1)):
            day_df = df[df["День"] == day][["Приём пищи", "Продукт", "Вес_на_человека_г", "Общий_вес_г"]]
            day_df.columns = ["Приём пищи", "Продукт", "На 1 чел (г)", "Всего (г)"]
            st.dataframe(day_df.reset_index(drop=True), use_container_width=True, hide_index=True)

with tab2:
    st.subheader("🛒 Список покупок")
    shopping_list = df.groupby("Продукт")["Общий_вес_г"].sum().reset_index()
    shopping_list.columns = ["Продукт", "Общий вес (г)"]
    shopping_list = shopping_list.sort_values("Общий вес (г)", ascending=False)
    st.dataframe(shopping_list, use_container_width=True, hide_index=True)

# --- ЭКСПОРТ В EXCEL (КАК НА СКРИНШОТЕ) ---
st.markdown("---")

def create_excel_like_screenshot():
    """Создаёт Excel файл в формате как на скриншоте"""
    wb = Workbook()
    ws = wb.active
    ws.title = "Раскладка"
    
    # Стили
    header_font = Font(name='Arial', size=11, bold=True)
    header_fill = PatternFill(start_color="B4C7E7", end_color="B4C7E7", fill_type="solid")
    meal_font = Font(name='Arial', size=11, bold=True)
    meal_fill = PatternFill(start_color="D9E2F3", end_color="D9E2F3", fill_type="solid")
    total_font = Font(name='Arial', size=11, bold=True)
    total_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
    left_align = Alignment(horizontal='left', vertical='center', wrap_text=True)
    
    # Строка 1: "Дата" + "День 1", "День 2", ...
    ws.cell(row=1, column=1, value="Дата").font = header_font
    ws.cell(row=1, column=1).fill = header_fill
    ws.cell(row=1, column=1).border = thin_border
    ws.cell(row=1, column=1).alignment = center_align
    
    for day in range(1, days + 1):
        col_start = 2 + (day - 1) * 2
        col_end = col_start + 1
        
        # Объединяем ячейки для "День N"
        ws.merge_cells(start_row=1, start_column=col_start, end_row=1, end_column=col_end)
        cell = ws.cell(row=1, column=col_start, value=f"День {day}")
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
        ws.cell(row=1, column=col_end).border = thin_border
    
    # Строка 2: даты
    ws.cell(row=2, column=1, value="").fill = header_fill
    ws.cell(row=2, column=1).border = thin_border
    for day in range(1, days + 1):
        col_start = 2 + (day - 1) * 2
        col_end = col_start + 1
        date_str = (start_date + timedelta(days=day-1)).strftime('%d %B').replace(' 0', ' ')
        # На русском
        months_ru = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня',
                     'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря']
        date_obj = start_date + timedelta(days=day-1)
        date_str = f"{date_obj.day} {months_ru[date_obj.month - 1]}"
        
        ws.merge_cells(start_row=2, start_column=col_start, end_row=2, end_column=col_end)
        cell = ws.cell(row=2, column=col_start, value=date_str)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
        ws.cell(row=2, column=col_end).border = thin_border
    
    # Строка 3: "На 1 ч" и "Всего"
    ws.cell(row=3, column=1, value="").fill = header_fill
    ws.cell(row=3, column=1).border = thin_border
    for day in range(1, days + 1):
        col_start = 2 + (day - 1) * 2
        col_end = col_start + 1
        
        cell1 = ws.cell(row=3, column=col_start, value="На 1 ч")
        cell1.font = header_font
        cell1.fill = header_fill
        cell1.alignment = center_align
        cell1.border = thin_border
        
        cell2 = ws.cell(row=3, column=col_end, value="Всего")
        cell2.font = header_font
        cell2.fill = header_fill
        cell2.alignment = center_align
        cell2.border = thin_border
    
    # Данные по приёмам пищи
    current_row = 4
    meals_order = ['Завтрак', 'Обед', 'Ужин', 'Перекус']
    
    for meal in meals_order:
        products = all_products[meal]
        if not products:
            continue
        
        # Определяем диапазон строк для объединения ячейки с названием приёма
        meal_start_row = current_row
        meal_end_row = current_row + len(products) - 1
        
        # Объединяем ячейку с названием приёма пищи
        if len(products) > 1:
            ws.merge_cells(start_row=meal_start_row, start_column=1, 
                          end_row=meal_end_row, end_column=1)
        
        cell_meal = ws.cell(row=meal_start_row, column=1, value=meal)
        cell_meal.font = meal_font
        cell_meal.fill = meal_fill
        cell_meal.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell_meal.border = thin_border
        
        # Заполняем продукты
        for i, product in enumerate(products):
            row = current_row + i
            
            # Название продукта
            cell_prod = ws.cell(row=row, column=1, value=product)
            cell_prod.font = Font(name='Arial', size=10)
            cell_prod.alignment = left_align
            cell_prod.border = thin_border
            
            # Данные по каждому дню
            for day in range(1, days + 1):
                col_start = 2 + (day - 1) * 2
                col_end = col_start + 1
                
                # Ищем продукт в данных этого дня
                na_1_ch = 0
                vsegо = 0
                for item in daily_data[day][meal]:
                    if item['Продукт'] == product:
                        na_1_ch = item['На_1_ч']
                        vsegо = item['Всего']
                        break
                
                cell_na = ws.cell(row=row, column=col_start, value=na_1_ch if na_1_ch > 0 else "")
                cell_na.font = Font(name='Arial', size=10)
                cell_na.alignment = center_align
                cell_na.border = thin_border
                cell_na.number_format = '0'
                
                cell_vs = ws.cell(row=row, column=col_end, value=vsegо if vsegо > 0 else "")
                cell_vs.font = Font(name='Arial', size=10)
                cell_vs.alignment = center_align
                cell_vs.border = thin_border
                cell_vs.number_format = '0'
        
        current_row = meal_end_row + 1
    
    # Строка "Итого"
    total_row = current_row
    cell_total_label = ws.cell(row=total_row, column=1, value="Итого")
    cell_total_label.font = total_font
    cell_total_label.fill = total_fill
    cell_total_label.alignment = center_align
    cell_total_label.border = thin_border
    
    for day in range(1, days + 1):
        col_start = 2 + (day - 1) * 2
        col_end = col_start + 1
        
        # Считаем итоги за день
        day_total_na = 0
        day_total_vs = 0
        for meal in meals_order:
            for item in daily_data[day][meal]:
                day_total_na += item['На_1_ч']
                day_total_vs += item['Всего']
        
        cell_na = ws.cell(row=total_row, column=col_start, value=day_total_na)
        cell_na.font = total_font
        cell_na.fill = total_fill
        cell_na.alignment = center_align
        cell_na.border = thin_border
        cell_na.number_format = '0'
        
        cell_vs = ws.cell(row=total_row, column=col_end, value=day_total_vs)
        cell_vs.font = total_font
        cell_vs.fill = total_fill
        cell_vs.alignment = center_align
        cell_vs.border = thin_border
        cell_vs.number_format = '0'
    
    # Ширина колонок
    ws.column_dimensions['A'].width = 20
    for day in range(1, days + 1):
        col_start = 2 + (day - 1) * 2
        col_end = col_start + 1
        ws.column_dimensions[get_column_letter(col_start)].width = 10
        ws.column_dimensions[get_column_letter(col_end)].width = 12
    
    # Сохраняем
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output.getvalue()

excel_data = create_excel_like_screenshot()

st.download_button(
    "📥 Скачать раскладку в Excel (как на скриншоте)",
    excel_data,
    f"raskladka_{people}chel_{days}dnei.xlsx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

st.caption(f"🏔️ Режим: {season} | Расчёт на {people} чел. × {days} дн. | Начало: {start_date.strftime('%d.%m.%Y')}")
