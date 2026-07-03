import asyncio
import aiosqlite
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.utils.keyboard import ReplyKeyboardBuilder, InlineKeyboardBuilder
from aiogram.types import ReplyKeyboardRemove, InlineKeyboardButton, InlineKeyboardMarkup

TOKEN = ""  # Введи сюда токен
ADMIN_ID = 000000000  # Введи сюда свой тг айди(ID)


bot = Bot(token=TOKEN)
dp = Dispatcher()
DB = "user_data.db"


class OrderSteps(StatesGroup):
    selecting_type = State()
    entering_weight = State()
    entering_wishes = State()


class ADMIN_MAX(StatesGroup):
    ADMIN_SETTINGS = State()


async def init_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            telegram_id INTEGER PRIMARY KEY,
            username TEXT,
            phone TEXT
        )""")
        await db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            cake_type TEXT,
            weight TEXT,
            wishes TEXT,
            photo_id TEXT,
            status TEXT DEFAULT 'new',
            FOREIGN KEY(user_id) REFERENCES users(telegram_id)
        )""")
        await db.commit()


async def add_user(telegram_id: int, username: str):
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (telegram_id, username) VALUES (?, ?)",
            (telegram_id, username)
        )
        await db.commit()


async def create_order(user_id: int, cake_type: str, weight: str, wishes: str) -> int:
    async with aiosqlite.connect(DB) as db:
        cursor = await db.execute(
            "INSERT INTO orders (user_id, cake_type, weight, wishes) VALUES (?, ?, ?, ?)",
            (user_id, cake_type, weight, wishes)
        )
        await db.commit()
        return cursor.lastrowid


async def update_order_status(order_id: int, new_status: str):
    async with aiosqlite.connect(DB) as db:
        await db.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        await db.commit()


def get_cake_inline_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🎂 Бисквитный торт", callback_data="cake_biscuit"))
    builder.add(InlineKeyboardButton(text="🥛 Молочная девочка", callback_data="cake_milk_girl"))
    builder.add(InlineKeyboardButton(text="🔴 Красный бархат", callback_data="cake_red_velvet"))
    builder.add(InlineKeyboardButton(text="🌀 Меренговый рулет", callback_data="cake_meringue_roll"))
    builder.add(InlineKeyboardButton(text="🧁 Трайфлы", callback_data="cake_trifles"))
    builder.add(InlineKeyboardButton(text="🏢 Двухъярусный торт", callback_data="cake_two_tier"))
    builder.adjust(2)
    return builder.as_markup()


def get_admin_keyboard(order_id: int, user_id: int, status: str, username: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if username and username != "Нет никнейма":

        builder.add(InlineKeyboardButton(text="💬 Написать клиенту", url=f"https://t.me{username}"))

    if status == "new":
        builder.add(InlineKeyboardButton(text="👨‍🍳 Начать готовить", callback_data=f"adm_cook_{order_id}_{user_id}"))
    elif status == "cooking":
        builder.add(InlineKeyboardButton(text="🎉 Готов! Оповестить", callback_data=f"adm_ready_{order_id}_{user_id}"))

    builder.adjust(1)
    return builder.as_markup()


@dp.message(CommandStart())
async def start(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username if message.from_user.username else "Нет никнейма"
    await add_user(telegram_id=user_id, username=username)

    builder = ReplyKeyboardBuilder()
    builder.add(types.KeyboardButton(text="Перейти к заказу тортов"))
    await message.answer(
        f"Привет {message.from_user.first_name}, я начинающий кондитер 🎂\n"
        "Смогу сделать:\nТрайфлы\nБисквитные торты\nМолочная девочка\nКрасный бархат\nМеренговый рулет\n\n"
        "Приветствуются ваши пожелания и примерные фото тортов.\n"
        "Цена торта зависит от декора.\n"
        "Бисквитные торты за 1кг - 1300 Рублей.\n"
        "Остальные торты за 1кг - 1500 рублей + Декор.",
        reply_markup=builder.as_markup(resize_keyboard=True)
    )


@dp.message(F.text.lower() == "перейти к заказу тортов")
async def step_to_go(message: types.Message, state: FSMContext):
    await message.answer("Отлично! Нажмите на нужный торт ниже 👇", reply_markup=ReplyKeyboardRemove())
    await message.answer("Выберите тип кондитерского изделия:", reply_markup=get_cake_inline_keyboard())
    await state.set_state(OrderSteps.selecting_type)


@dp.callback_query(OrderSteps.selecting_type, F.data.startswith("cake_"))
async def select_type_cake(callback: types.CallbackQuery, state: FSMContext):
    cake_names = {
        "cake_biscuit": "Бисквитный торт",
        "cake_milk_girl": "Молочная девочка",
        "cake_red_velvet": "Красный бархат",
        "cake_meringue_roll": "Меренговый рулет",
        "cake_trifles": "Трайфлы",
        "cake_two_tier": "Двухъярусный торт"
    }
    chosen_cake = cake_names.get(callback.data, "Неизвестный торт")
    await state.update_data(type_cake=chosen_cake)
    await callback.message.edit_text(f"Выбрано: **{chosen_cake}** ✅")
    await callback.message.answer("Введите желаемый вес (например: 2 кг или 1.5):")
    await state.set_state(OrderSteps.entering_weight)
    await callback.answer()


@dp.message(OrderSteps.entering_weight)
async def enter_weight(message: types.Message, state: FSMContext):
    await state.update_data(weight=message.text)
    await message.answer("Вес записан! Теперь подробно опишите ваши пожелания (начинка, пропитка, декор):")
    await state.set_state(OrderSteps.entering_wishes)


@dp.message(OrderSteps.entering_wishes)
async def wishes(message: types.Message, state: FSMContext):
    await state.update_data(wishes=message.text)
    user_data = await state.get_data()
    cake = user_data["type_cake"]
    weight = user_data["weight"]
    wishes_text = user_data["wishes"]
    username = message.from_user.username if message.from_user.username else "Нет никнейма"

    order_id = await create_order(
        user_id=message.from_user.id,
        cake_type=cake,
        weight=weight,
        wishes=wishes_text
    )

    await message.answer(
        f"🎉 **Ваша заявка успешно оформлена!**\n\n"
        f"Детали заказа №{order_id}:\n"
        f"• Изделие: {cake}\n"
        f"• Вес: {weight}\n"
        f"• Пожелания: {wishes_text}\n\n"
        f"Для детального обсуждения декора и отправки референсов/фото, пожалуйста, напишите кондитеру: @твой_ник_в_тг.\n"
        f"Сейчас заказ отправлен на рассмотрение!"
    )

    admin_text = (
        f"🔔 **Поступил новый заказ №{order_id}!**\n\n"
        f"Клиент: @{username} (ID: {message.from_user.id})\n"
        f"Что заказано: {cake}\n"
        f"Вес: {weight}\n"
        f"Пожелания: {wishes_text}"
    )
    await bot.send_message(
        chat_id=ADMIN_ID,
        text=admin_text,
        reply_markup=get_admin_keyboard(order_id, message.from_user.id, "new", username)
    )
    await state.clear()


@dp.callback_query(F.data.startswith("adm_cook_"))
async def admin_cook_process(callback: types.CallbackQuery):
    _, _, order_id, user_id = callback.data.split("_")
    order_id, user_id = int(order_id), int(user_id)
    await update_order_status(order_id, "cooking")


    username = "Нет никнейма"
    if "@" in callback.message.text:
        try:
            username = callback.message.text.split("@")[1].split()[0]
        except Exception:
            pass

    await callback.message.edit_reply_markup(
        reply_markup=get_admin_keyboard(order_id, user_id, "cooking", username)
    )
    await callback.answer("Заказ переведен в статус 'В работе'")
    await bot.send_message(
        chat_id=user_id,
        text="👨‍🍳 **Ваш заказ принят в работу!** Кондитер приступил к приготовлению."
    )


@dp.callback_query(F.data.startswith("adm_ready_"))
async def admin_ready_process(callback: types.CallbackQuery):
    _, _, order_id, user_id = callback.data.split("_")
    order_id, user_id = int(order_id), int(user_id)
    await update_order_status(order_id, "ready")

    await callback.message.edit_text(text=callback.message.text + "\n\n✅ **ЗАКАЗ ВЫПОЛНЕН**")
    await callback.answer("Клиент успешно оповещен!")

    await bot.send_message(
        chat_id=user_id,
        text=f"🥳 **Ваш заказ №{order_id} полностью готов!**\n\nМожно связываться с кондитером (@твой_ник_в_тг) и договариваться о времени самовывоза!"
    )


async def main():
    await init_db()
    print("Бот кондитера успешно запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
