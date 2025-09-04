import asyncio
import logging
import json
import os
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import ReplyKeyboardRemove
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

API_TOKEN = "8490015816:AAE60n3QU8d96wvjRpNbvVsugMb7EZTh_vg"
ADMIN_CHAT_ID = 469321199

bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

USERS_FILE = "users.json"
ORDERS_FILE = "orders.json"

def load_data(filename):
    if os.path.exists(filename):
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_data(filename, data):
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

users_data = load_data(USERS_FILE)
orders_history = load_data(ORDERS_FILE)

class OrderState(StatesGroup):
    choosing_category = State()
    choosing_product = State()
    choosing_size = State()
    choosing_additives = State()
    choosing_additive_type = State()
    choosing_bubble_tea = State()
    choosing_tea_type = State()
    choosing_base = State()
    choosing_juice_ball = State()
    choosing_time = State()
    custom_time = State()
    confirming_order = State()
    feedback = State()
    feedback_comment = State()

MENU = {
    "☕ Классика": {
        "Двойной эспрессо": {"M": 100},
        "Американо": {"S": 110, "M": 130, "L": 160},
        "Капучино": {"S": 135, "M": 170, "L": 200},
        "Мокачино": {"M": 190, "L": 220},
        "Латте": {"M": 170, "L": 200},
        "Флэт-уайт": {"S": 160, "M": 200},
        "Раф": {"M": 210, "L": 230}
    },
    "🌟 Авторские": {
        "PROFAMILY": {"M": 250},
        "Баунти спешиал": {"M": 250},
        "Мятный экстаз": {"M": 250}
    },
    "🍵 Не кофе": {
        "Какао": {"M": 170, "L": 200},
        "Горячий шоколад": {"M": 180, "L": 200},
        "Матча-латте": {"M": 190, "L": 200},
        "Бейбичино": {"M": 190}
    },
    "🍃 Чай листовой": {
        "Ассам": {"M": 100, "L": 120},
        "Сенча": {"M": 100, "L": 120},
        "Фруктовый": {"M": 100, "L": 120},
        "Молочный улун": {"M": 100, "L": 120}
    },
    "🧊 Холодные напитки": {
        "Айс-латте": {"L": 180, "XL": 200},
        "Эспрессо-тоник": {"L": 200},
        "Бамбл кофе": {"L": 250},
        "Айс-какао": {"L": 190},
        "Айс-матча": {"L": 215}
    },
    "🫧 Бабл Ти": {
        "Конструктор Бабл Ти": {"XL": 380}
    }
}

BUBBLE_TEA_OPTIONS = {
    "Чай": ["Черный", "Зеленый", "Фруктовый", "Улун"],
    "Основа": ["Клубника", "Черника", "Киви", "Маракуйя"],
    "Джус болл": ["Личи", "Виноград", "Клубника", "Черника"]
}

ADDITIVES = {
    "Сиропы": {
        "price": 35,
        "items": [
            "Черная карамель", "Сгущенное молоко", "Карамель двойного обжига солью",
            "Стручки Бурбонской ванили", "Шоколадный трюфель", "Табак-ваниль",
            "Лесной орех", "Имбирный пряник", "Малина с листьями", "Лаванда",
            "Фисташка", "Ирландский крем", "Восточные пряности", "Кокос",
            "Бабл Гам", "Кашемировый Персик", "Тайский манго", "Банановый сок",
            "Мята с эвкалиптом", "Лемонграсс", "Маршмеллоу"
        ]
    },
    "Альтернативное молоко": {
        "price": 0,
        "items": [
            "Кокосовое 80₽", "Банановое 80₽", "Миндальное 80₽", "Овсяное 50₽"
        ]
    },
    "Другие добавки": {
        "price": 0,
        "items": [
            "Сливки 45₽", "Маршмеллоу 30₽"
        ]
    }
}

SIZES = {"S": "200 мл", "M": "300 мл", "L": "400 мл", "XL": "500 мл"}

def is_discount_time():
    now = datetime.now().time()
    return now >= datetime.strptime("17:00", "%H:%M").time() and now <= datetime.strptime("21:00", "%H:%M").time()

def main_menu():
    keyboard = [
        [types.KeyboardButton(text="☕ Меню")],
        [types.KeyboardButton(text="📅 Сделать заказ")],
        [types.KeyboardButton(text="🔄 Повторить заказ")],
        [types.KeyboardButton(text="🎟 Карта лояльности")],
        [types.KeyboardButton(text="⭐ Акции дня")],
        [types.KeyboardButton(text="📞 Обратная связь")],
        [types.KeyboardButton(text="👑 Написать руководителю")]
    ]
    return types.ReplyKeyboardMarkup(resize_keyboard=True, keyboard=keyboard)

def categories_keyboard():
    builder = ReplyKeyboardBuilder()
    for category in MENU.keys():
        builder.button(text=category)
    builder.button(text="↩️ Назад")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def rating_keyboard():
    keyboard = [
        [types.KeyboardButton(text="⭐"), types.KeyboardButton(text="⭐⭐")],
        [types.KeyboardButton(text="⭐⭐⭐"), types.KeyboardButton(text="⭐⭐⭐⭐")],
        [types.KeyboardButton(text="⭐⭐⭐⭐⭐")],
        [types.KeyboardButton(text="↩️ Назад")]
    ]
    return types.ReplyKeyboardMarkup(resize_keyboard=True, keyboard=keyboard)

def time_keyboard():
    keyboard = [
        [types.KeyboardButton(text="⏱ Ближайшее")],
        [types.KeyboardButton(text="⏱ Через 5 мин")],
        [types.KeyboardButton(text="⏱ Через 10 мин")],
        [types.KeyboardButton(text="🕒 Указать время")],
        [types.KeyboardButton(text="↩️ Назад")]
    ]
    return types.ReplyKeyboardMarkup(resize_keyboard=True, keyboard=keyboard)

def time_inline_keyboard():
    builder = InlineKeyboardBuilder()
    now = datetime.now()
    for i in range(0, 121, 30):
        if i == 0:
            time_text = "Сейчас"
            callback_data = "time_now"
        else:
            time_delta = timedelta(minutes=i)
            future_time = now + time_delta
            time_text = future_time.strftime("%H:%M")
            callback_data = f"time_{future_time.strftime('%H:%M')}"
        builder.button(text=time_text, callback_data=callback_data)
    builder.button(text="✏️ Свое время", callback_data="time_custom")
    builder.adjust(2)
    return builder.as_markup()

def confirm_keyboard():
    keyboard = [
        [types.KeyboardButton(text="✅ Подтвердить")],
        [types.KeyboardButton(text="❌ Отменить")],
        [types.KeyboardButton(text="↩️ Назад")]
    ]
    return types.ReplyKeyboardMarkup(resize_keyboard=True, keyboard=keyboard)

def additive_types_keyboard():
    builder = ReplyKeyboardBuilder()
    for additive_type in ADDITIVES.keys():
        builder.button(text=additive_type)
    builder.button(text="✅ Завершить выбор")
    builder.button(text="↩️ Назад")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

def repeat_order_keyboard(user_id):
    builder = ReplyKeyboardBuilder()
    if user_id in orders_history and orders_history[user_id]:
        last_orders = orders_history[user_id][-3:]
        for i, order in enumerate(reversed(last_orders), 1):
            product = order.get('product', 'Неизвестно')
            size = order.get('size', '')
            builder.button(text=f"🔄 {i}: {product} {size}")
    builder.button(text="↩️ Назад")
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)

def create_bubble_tea_keyboard(step):
    builder = ReplyKeyboardBuilder()
    options = BUBBLE_TEA_OPTIONS[step]
    for option in options:
        builder.button(text=option)
    builder.button(text="↩️ Назад")
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True)

@dp.message(CommandStart())
async def on_start(message: types.Message):
    user_id = str(message.from_user.id)
    if user_id not in users_data:
        users_data[user_id] = {"loyalty_points": 0, "orders_count": 0, "user_name": message.from_user.full_name}
        save_data(USERS_FILE, users_data)
    await message.answer(
        "Привет! 👋 Добро пожаловать в кофейню PROКОФЕ ☕\n\n"
        "Я помогу тебе:\n"
        "— Сделать заказ к времени ⏰\n"
        "— Посмотреть меню 🍩\n"
        "— Проверить карту лояльности 🎟\n\n"
        "Выбирай команду ниже 👇",
        reply_markup=main_menu()
    )

@dp.message(F.text == "👑 Написать руководителю")
async def contact_admin(message: types.Message):
    await message.answer("Вы можете написать руководителю напрямую: @ваш_username")

@dp.message(F.text == "☕ Меню")
async def on_menu(message: types.Message):
    menu_text = "📋 Меню PROКОФЕ:\n\n"
    for category, products in MENU.items():
        menu_text += f"**{category}:**\n"
        for product, sizes in products.items():
            sizes_text = ", ".join([f"{size} {price}₽" for size, price in sizes.items()])
            menu_text += f"• {product}: {sizes_text}\n"
        menu_text += "\n"
    if is_discount_time():
        menu_text += "🔥 **СЕЙЧАС АКЦИЯ!** 20% скидка на кофе с 17:00 до 21:00\n"
    await message.answer(menu_text, parse_mode="Markdown")

@dp.message(F.text == "🎟 Карта лояльности")
async def on_loyalty(message: types.Message):
    user_id = str(message.from_user.id)
    if user_id in users_data:
        points = users_data[user_id]["loyalty_points"]
        orders = users_data[user_id]["orders_count"]
        await message.answer(
            f"🎟 Ваша карта лояльности:\n"
            f"☕ Выпито чашек: {orders}\n"
            f"⭐ Накоплено: {points}/7\n"
            f"🎉 Каждая 7-я чашка - бесплатно!\n\n"
            f"До бесплатного кофе осталось: {7 - points} чашек"
        )
    else:
        await message.answer("У вас пока нет накоплений. Сделайте первый заказ!")

@dp.message(F.text == "🔄 Повторить заказ")
async def repeat_order(message: types.Message):
    user_id = str(message.from_user.id)
    if user_id in orders_history and orders_history[user_id]:
        await message.answer("Выберите заказ для повторения:", reply_markup=repeat_order_keyboard(user_id))
    else:
        await message.answer("У вас пока нет предыдущих заказов.")

@dp.message(F.text.startswith("🔄 "))
async def process_repeat_order(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id in orders_history and orders_history[user_id]:
        try:
            order_index = int(message.text.split(":")[0].replace("🔄 ", "").strip()) - 1
            last_orders = orders_history[user_id][-3:]
            if 0 <= order_index < len(last_orders):
                order_data = last_orders[order_index]
                await state.set_data(order_data)
                await state.set_state(OrderState.choosing_time)
                order_text = format_order_text(order_data)
                await message.answer(f"Выбран заказ:\n{order_text}\n\nВыберите время:", reply_markup=time_keyboard())
            else:
                await message.answer("Заказ не найден")
        except (ValueError, IndexError):
            await message.answer("Ошибка выбора заказа")
    else:
        await message.answer("Заказы не найдены")

@dp.message(F.text == "📅 Сделать заказ")
async def start_order(message: types.Message, state: FSMContext):
    await state.set_state(OrderState.choosing_category)
    await message.answer("Выберите категорию:", reply_markup=categories_keyboard())

@dp.message(OrderState.choosing_category)
async def category_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.clear()
        await message.answer("Главное меню", reply_markup=main_menu())
        return
    if message.text in MENU:
        await state.update_data(category=message.text)
        if message.text == "🫧 Бабл Ти":
            await state.set_state(OrderState.choosing_bubble_tea)
            await message.answer("Выберите тип чая для Бабл Ти:", reply_markup=create_bubble_tea_keyboard("Чай"))
        else:
            await state.set_state(OrderState.choosing_product)
            builder = ReplyKeyboardBuilder()
            for product in MENU[message.text].keys():
                builder.button(text=product)
            builder.button(text="↩️ Назад")
            builder.adjust(2)
            await message.answer("Выберите напиток:", reply_markup=builder.as_markup(resize_keyboard=True))
    else:
        await message.answer("Пожалуйста, выберите категорию из списка.")

@dp.message(OrderState.choosing_bubble_tea)
async def bubble_tea_tea_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderState.choosing_category)
        await message.answer("Выберите категорию:", reply_markup=categories_keyboard())
        return
    if message.text in BUBBLE_TEA_OPTIONS["Чай"]:
        await state.update_data(bubble_tea_tea=message.text)
        await state.set_state(OrderState.choosing_base)
        await message.answer("Выберите основу:", reply_markup=create_bubble_tea_keyboard("Основа"))
    else:
        await message.answer("Пожалуйста, выберите тип чая из списка.")

@dp.message(OrderState.choosing_base)
async def bubble_tea_base_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderState.choosing_bubble_tea)
        await message.answer("Выберите тип чая:", reply_markup=create_bubble_tea_keyboard("Чай"))
        return
    if message.text in BUBBLE_TEA_OPTIONS["Основа"]:
        await state.update_data(bubble_tea_base=message.text)
        await state.set_state(OrderState.choosing_juice_ball)
        await message.answer("Выберите джус болл:", reply_markup=create_bubble_tea_keyboard("Джус болл"))
    else:
        await message.answer("Пожалуйста, выберите основу из списка.")

@dp.message(OrderState.choosing_juice_ball)
async def bubble_tea_juice_ball_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderState.choosing_base)
        await message.answer("Выберите основу:", reply_markup=create_bubble_tea_keyboard("Основа"))
        return
    if message.text in BUBBLE_TEA_OPTIONS["Джус болл"]:
        await state.update_data(bubble_tea_juice_ball=message.text)
        await state.update_data(product="Конструктор Бабл Ти")
        await state.update_data(size="XL")
        await state.update_data(price=380)
        data = await state.get_data()
        bubble_tea_text = f"Бабл Ти: {data['bubble_tea_tea']} чай, {data['bubble_tea_base']} основа, {data['bubble_tea_juice_ball']} джус болл"
        await state.update_data(bubble_tea_text=bubble_tea_text)
        await state.set_state(OrderState.choosing_additives)
        await message.answer("Хотите добавить что-то еще?", reply_markup=additive_types_keyboard())
    else:
        await message.answer("Пожалуйста, выберите джус болл из списка.")

@dp.message(OrderState.choosing_product)
async def product_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderState.choosing_category)
        await message.answer("Выберите категорию:", reply_markup=categories_keyboard())
        return
    data = await state.get_data()
    category = data.get("category")
    if category and message.text in MENU[category]:
        await state.update_data(product=message.text)
        await state.set_state(OrderState.choosing_size)
        builder = ReplyKeyboardBuilder()
        for size in MENU[category][message.text].keys():
            price = MENU[category][message.text][size]
            builder.button(text=f"{size} - {price}₽")
        builder.button(text="↩️ Назад")
        builder.adjust(2)
        await message.answer("Выберите размер:", reply_markup=builder.as_markup(resize_keyboard=True))
    else:
        await message.answer("Пожалуйста, выберите напиток из списка.")

@dp.message(OrderState.choosing_size)
async def size_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        data = await state.get_data()
        category = data.get("category")
        if category:
            await state.set_state(OrderState.choosing_product)
            builder = ReplyKeyboardBuilder()
            for product in MENU[category].keys():
                builder.button(text=product)
            builder.button(text="↩️ Назад")
            builder.adjust(2)
            await message.answer("Выберите напиток:", reply_markup=builder.as_markup(resize_keyboard=True))
        return
    data = await state.get_data()
    category = data.get("category")
    product = data.get("product")
    if category and product:
        selected_size = message.text.split(" - ")[0]
        if selected_size in MENU[category][product]:
            price = MENU[category][product][selected_size]
            await state.update_data(size=selected_size, price=price)
            await state.set_state(OrderState.choosing_additives)
            await message.answer("Хотите добавить что-то еще?", reply_markup=additive_types_keyboard())
        else:
            await message.answer("Пожалуйста, выберите размер из списка.")

@dp.message(OrderState.choosing_additives)
async def additive_type_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        data = await state.get_data()
        if data.get("category") == "🫧 Бабл Ти":
            await state.set_state(OrderState.choosing_juice_ball)
            await message.answer("Выберите джус болл:", reply_markup=create_bubble_tea_keyboard("Джус болл"))
        else:
            await state.set_state(OrderState.choosing_size)
            category = data.get("category")
            product = data.get("product")
            if category and product:
                builder = ReplyKeyboardBuilder()
                for size in MENU[category][product].keys():
                    builder.button(text=f"{size} - {MENU[category][product][size]}₽")
                builder.button(text="↩️ Назад")
                builder.adjust(2)
                await message.answer("Выберите размер:", reply_markup=builder.as_markup(resize_keyboard=True))
        return
    if message.text == "✅ Завершить выбор":
        await state.set_state(OrderState.choosing_time)
        await message.answer("Выберите время:", reply_markup=time_keyboard())
        return
    if message.text in ADDITIVES:
        await state.update_data(current_additive_type=message.text)
        await state.set_state(OrderState.choosing_additive_type)
        builder = ReplyKeyboardBuilder()
        for item in ADDITIVES[message.text]["items"]:
            builder.button(text=item)
        builder.button(text="↩️ Назад")
        builder.adjust(2)
        await message.answer(f"Выберите {message.text.lower()}:", reply_markup=builder.as_markup(resize_keyboard=True))
    else:
        await message.answer("Пожалуйста, выберите категорию добавок из списка.")

@dp.message(OrderState.choosing_additive_type)
async def additive_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderState.choosing_additives)
        await message.answer("Хотите добавить что-то еще?", reply_markup=additive_types_keyboard())
        return
    data = await state.get_data()
    additive_type = data.get("current_additive_type")
    if additive_type and any(message.text.startswith(item) for item in ADDITIVES[additive_type]["items"]):
        additives = data.get("additives", [])
        additives.append(f"{additive_type}: {message.text}")
        await state.update_data(additives=additives)
        await message.answer(f"Добавлено: {message.text}")
        await state.set_state(OrderState.choosing_additives)
        await message.answer("Хотите добавить что-то еще?", reply_markup=additive_types_keyboard())
    else:
        await message.answer("Пожалуйста, выберите добавку из списка.")

@dp.message(OrderState.choosing_time)
async def time_chosen(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderState.choosing_additives)
        await message.answer("Хотите добавить что-то еще?", reply_markup=additive_types_keyboard())
        return
    if message.text == "🕒 Указать время":
        await state.set_state(OrderState.custom_time)
        await message.answer("Выберите время:", reply_markup=time_inline_keyboard())
        return
    time_choice = message.text
    order_time = ""
    if time_choice == "⏱ Ближайшее":
        order_time = "ближайшее время"
    elif time_choice == "⏱ Через 5 мин":
        order_time = "через 5 минут"
    elif time_choice == "⏱ Через 10 мин":
        order_time = "через 10 минут"
    await state.update_data(order_time=order_time)
    await confirm_order_state(message, state)

@dp.callback_query(F.data.startswith("time_"))
async def process_time_callback(callback: types.CallbackQuery, state: FSMContext):
    data = callback.data
    if data == "time_now":
        order_time = "сейчас"
    elif data == "time_custom":
        await callback.message.answer("Введите время в формате ЧЧ:ММ (например: 14:30):")
        await callback.answer()
        return
    else:
        time_str = data.replace("time_", "")
        order_time = f"на {time_str}"
    await state.update_data(order_time=order_time)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(f"Время выбрано: {order_time}")
    await confirm_order_state(callback.message, state)
    await callback.answer()

@dp.message(OrderState.custom_time)
async def custom_time_input(message: types.Message, state: FSMContext):
    try:
        datetime.strptime(message.text, "%H:%M")
        await state.update_data(order_time=f"на {message.text}")
        await confirm_order_state(message, state)
    except ValueError:
        await message.answer("Пожалуйста, введите время в формате ЧЧ:ММ (например: 14:30):")

async def confirm_order_state(message: types.Message, state: FSMContext):
    data = await state.get_data()
    order_text = format_order_text(data)
    await state.set_state(OrderState.confirming_order)
    await message.answer(f"Проверьте ваш заказ:\n\n{order_text}\n\nПодтверждаете?", reply_markup=confirm_keyboard())

@dp.message(F.text == "⭐ Акции дня")
async def on_promotions(message: types.Message):
    promotion_text = "🔥 Акции дня:\n\n• С 17:00 до 21:00 - 20% скидка на весь кофе!\n\n"
    if is_discount_time():
        promotion_text += "🎉 СЕЙЧАС ДЕЙСТВУЕТ СКИДКА 20% НА КОФЕ!"
    else:
        promotion_text += "⏳ Скидка действует с 17:00 до 21:00"
    await message.answer(promotion_text)

@dp.message(F.text == "📞 Обратная связь")
async def on_feedback(message: types.Message, state: FSMContext):
    await state.set_state(OrderState.feedback)
    await message.answer("Пожалуйста, оцените наше обслуживание:\n", reply_markup=rating_keyboard())

@dp.message(OrderState.feedback)
async def feedback_received(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.clear()
        await message.answer("Главное меню", reply_markup=main_menu())
        return
    rating = message.text.count('⭐')
    if 1 <= rating <= 5:
        await state.update_data(rating=rating)
        if rating < 5:
            await state.set_state(OrderState.feedback_comment)
            await message.answer("Спасибо за оценку! Пожалуйста, напишите, что мы можем улучшить:")
        else:
            await message.answer("Спасибо за высшую оценку! Мы рады, что вам всё понравилось! 💖", reply_markup=main_menu())
            await state.clear()
    else:
        await message.answer("Пожалуйста, выберите оценку из кнопок")

@dp.message(OrderState.feedback_comment)
async def feedback_comment_received(message: types.Message, state: FSMContext):
    data = await state.get_data()
    rating = data.get('rating', 0)
    comment = message.text
    try:
        await bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"📝 НОВЫЙ ОТЗЫВ!\n\n👤 От: {message.from_user.full_name}\n⭐ Оценка: {rating}/5\n💬 Комментарий: {comment}"
        )
    except Exception as e:
        logger.error(f"Ошибка отправки отзыва админу: {e}")
    await message.answer("Спасибо за ваш отзыв! Мы обязательно учтем ваши пожелания! 💖", reply_markup=main_menu())
    await state.clear()

@dp.message(OrderState.confirming_order)
async def confirm_order(message: types.Message, state: FSMContext):
    if message.text == "↩️ Назад":
        await state.set_state(OrderState.choosing_time)
        await message.answer("Выберите время:", reply_markup=time_keyboard())
        return
    if message.text == "❌ Отменить":
        await state.clear()
        await message.answer("Заказ отменен.", reply_markup=main_menu())
        return
    if message.text == "✅ Подтвердить":
        data = await state.get_data()
        user_id = str(message.from_user.id)
        user_name = message.from_user.full_name
        if user_id not in orders_history:
            orders_history[user_id] = []
        order_data = {
            **data,
            "user_id": user_id,
            "user_name": user_name,
            "timestamp": datetime.now().isoformat()
        }
        orders_history[user_id].append(order_data)
        save_data(ORDERS_FILE, orders_history)
        if user_id not in users_data:
            users_data[user_id] = {"loyalty_points": 0, "orders_count": 0, "user_name": user_name}
        users_data[user_id]["orders_count"] += 1
        users_data[user_id]["loyalty_points"] = (users_data[user_id]["orders_count"] % 7)
        save_data(USERS_FILE, users_data)
        order_text = format_order_text(data)
        total_price = calculate_total_price(data)
        discount_applied = False
        if is_discount_time() and data.get("category") in ["☕ Классика", "🌟 Авторские"]:
            discount = total_price * 0.2
            total_price -= discount
            discount_applied = True
        if users_data[user_id]["loyalty_points"] == 0:
            total_price = 0
            bonus_text = "🎉 Бесплатный кофе за 7-ю покупку!"
        else:
            bonus_text = f"Накоплено: {users_data[user_id]['loyalty_points']}/7"
        discount_text = "🔥 Скидка 20% применена!\n" if discount_applied else ""
        await message.answer(
            f"✅ Заказ принят!\n\n{order_text}\n{discount_text}💵 Итого к оплате: {total_price}₽\n{bonus_text}\n\nОжидаем вас! ☕",
            reply_markup=main_menu()
        )
        try:
            await bot.send_message(
                chat_id=ADMIN_CHAT_ID,
                text=f"📦 НОВЫЙ ЗАКАЗ!\n\n👤 От: {user_name}\n📞 @{message.from_user.username if message.from_user.username else 'нет username'}\n{order_text}\n💵 Сумма: {total_price}₽\n⏰ Время: {datetime.now().strftime('%H:%M:%S')}"
            )
        except Exception as e:
            logger.error(f"Ошибка отправки заказа админу: {e}")
        await state.clear()

def format_order_text(data):
    if data.get("category") == "🫧 Бабл Ти":
        text = f"🫧 {data.get('bubble_tea_text', 'Бабл Ти')}\n"
    else:
        text = f"☕ {data.get('product', '')} {data.get('size', '')}\n"
    text += f"⏰ Время: {data.get('order_time', '')}\n"
    additives = data.get('additives', [])
    if additives:
        text += "➕ Добавки:\n"
        for additive in additives:
            text += f"   - {additive}\n"
    base_price = data.get('price', 0)
    total = calculate_total_price(data)
    discount_applied = False
    if is_discount_time() and data.get("category") in ["☕ Классика", "🌟 Авторские"]:
        discount = total * 0.2
        total -= discount
        discount_applied = True
        text += f"💵 Базовая цена: {base_price}₽\n"
        text += f"🎉 Скидка 20%: -{discount}₽\n"
    text += f"💵 Итого: {total}₽"
    return text

def calculate_total_price(data):
    base_price = data.get('price', 0)
    additives = data.get('additives', [])
    total = base_price
    for additive in additives:
        if "Сиропы:" in additive:
            total += 35
        elif "Кокосовое" in additive or "Банановое" in additive or "Миндальное" in additive:
            total += 80
        elif "Овсяное" in additive:
            total += 50
        elif "Сливки" in additive:
            total += 45
        elif "Маршмеллоу" in additive:
            total += 30
    if is_discount_time() and data.get("category") in ["☕ Классика", "🌟 Авторские"]:
        total *= 0.8
    return int(total)

@dp.message()
async def handle_other_messages(message: types.Message):
    await message.answer("Используйте кнопки меню для навигации 📱", reply_markup=main_menu())

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())