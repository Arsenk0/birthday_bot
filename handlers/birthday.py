from aiogram import Router, F  # type: ignore
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton  # type: ignore
from aiogram.fsm.context import FSMContext  # type: ignore
from aiogram.fsm.state import State, StatesGroup  # type: ignore

import database  # type: ignore
from handlers.start import main_menu_keyboard  # type: ignore

router = Router()

RELATIONS = ["Мама", "Тато", "Брат", "Сестра", "Друг", "Подруга", "Партнер/ка", "Колега", "Інше"]


class AddBirthday(StatesGroup):
    waiting_name = State()
    waiting_date = State()
    waiting_relation = State()
    waiting_interests = State()


class DeleteBirthday(StatesGroup):
    waiting_id = State()


def relation_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    row = []
    for i, rel in enumerate(RELATIONS):
        row.append(InlineKeyboardButton(text=rel, callback_data=f"rel_{rel}"))
        if len(row) == 3:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


# ─── Додати день народження ───────────────────────────────────────────────────

@router.callback_query(F.data == "add_birthday")
async def cb_add_birthday(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.edit_text(
        "➕ *Додавання нового дня народження*\n\n"
        "Введи *ім'я* людини:",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 Скасувати", callback_data="to_main_menu")]
        ])
    )
    await state.set_state(AddBirthday.waiting_name)
    await callback.answer()


@router.callback_query(F.data == "to_main_menu")
async def to_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text(
        "🎂 *Головне меню*\n\nОбери дію нижче:",
        reply_markup=main_menu_keyboard(),
        parse_mode="Markdown"
    )
    await callback.answer()


@router.message(AddBirthday.waiting_name)
async def process_name(message: Message, state: FSMContext) -> None:
    await state.update_data(name=message.text.strip())
    await message.answer(
        "📅 Введи *дату народження* у форматі *ДД.ММ*\n"
        "Наприклад: `15.03`",
        parse_mode="Markdown",
    )
    await state.set_state(AddBirthday.waiting_date)


@router.message(AddBirthday.waiting_date)
async def process_date(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    try:
        day, month = map(int, text.split("."))
        if not (1 <= month <= 12 and 1 <= day <= 31):
            raise ValueError()
        birth_date = f"{month:02d}-{day:02d}"
    except ValueError:
        await message.answer("❌ Невірний формат. Введи дату як *ДД.ММ*, наприклад: `15.03`", parse_mode="Markdown")
        return

    await state.update_data(birth_date=birth_date)
    await message.answer(
        "👥 Хто ця людина?",
        reply_markup=relation_keyboard(),
    )
    await state.set_state(AddBirthday.waiting_relation)


@router.callback_query(AddBirthday.waiting_relation, F.data.startswith("rel_"))
async def process_relation(callback: CallbackQuery, state: FSMContext) -> None:
    relation = callback.data.removeprefix("rel_")
    await state.update_data(relation=relation)
    await callback.message.edit_text(
        "🎯 Які *інтереси або хобі* у цієї людини?\n\n"
        "Введи через кому або напиши `пропустити`",
        parse_mode="Markdown",
    )
    await state.set_state(AddBirthday.waiting_interests)
    await callback.answer()


@router.message(AddBirthday.waiting_interests)
async def process_interests(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    interests = "" if text.lower() == "пропустити" else text
    data = await state.get_data()

    await database.add_birthday(
        user_id=message.from_user.id,
        name=data["name"],
        birth_date=data["birth_date"],
        relation=data["relation"],
        interests=interests,
    )
    await state.clear()

    month, day = map(int, data["birth_date"].split("-"))
    await message.answer(
        f"✅ *{data['name']}* додано!\n\n"
        f"📅 Дата: *{day:02d}.{month:02d}*\n"
        f"👤 Стосунки: *{data['relation']}*\n"
        f"🎯 Інтереси: *{interests if interests else 'не вказано'}*\n\n"
        "Я нагадаю тобі за 7 днів до свята та в сам день 🎉",
        parse_mode="Markdown",
    )


# ─── Переглянути всі записи ───────────────────────────────────────────────────

class EditBirthday(StatesGroup):
    waiting_name = State()
    waiting_date = State()
    waiting_relation = State()
    waiting_interests = State()


@router.callback_query(F.data == "list_birthdays")
async def cb_list_birthdays(callback: CallbackQuery) -> None:
    records = await database.get_all(user_id=callback.from_user.id)

    if not records:
        await callback.message.edit_text(
            "📋 У тебе поки що немає записів.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 Назад", callback_data="to_main_menu")]
            ])
        )
        await callback.answer()
        return

    buttons = []
    for r in records:
        month, day = map(int, r["birth_date"].split("-"))
        buttons.append([
            InlineKeyboardButton(
                text=f"👤 {r['name']} ({day:02d}.{month:02d})",
                callback_data=f"bday_{r['id']}",
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 Назад до меню", callback_data="to_main_menu")])

    await callback.message.edit_text(
        "📋 *Твій список іменинників:*\nОбери когось для деталей:", 
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("bday_"))
async def process_bday_detail(callback: CallbackQuery) -> None:
    birthday_id = int(callback.data.removeprefix("bday_"))
    record = await database.get_by_id(birthday_id)
    if not record:
        await callback.message.edit_text(
            "❌ Запис не знайдено.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔙 До списку", callback_data="list_birthdays")]
            ])
        )
        await callback.answer()
        return

    month, day = map(int, record["birth_date"].split("-"))
    text = (
        f"👤 *Ім'я:* {record['name']}\n"
        f"📅 *Дата:* {day:02d}.{month:02d}\n"
        f"👥 *Стосунки:* {record['relation']}\n"
        f"🎯 *Інтереси:* {record['interests'] if record['interests'] else 'не вказано'}"
    )

    buttons = [
        [InlineKeyboardButton(text="🎁 Підібрати подарунок (AI)", callback_data=f"giftpick_{birthday_id}")],
        [InlineKeyboardButton(text="✏️ Редагувати", callback_data=f"edit_{birthday_id}"),
         InlineKeyboardButton(text="❌ Видалити", callback_data=f"del_{birthday_id}")],
        [InlineKeyboardButton(text="🔙 До списку", callback_data="list_birthdays")]
    ]

    await callback.message.edit_text(
        text,
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("del_"))
async def process_delete(callback: CallbackQuery) -> None:
    birthday_id = int(callback.data.removeprefix("del_"))
    record = await database.get_by_id(birthday_id)

    if record:
        await database.delete_birthday(birthday_id)
        text = f"✅ Запис *{record['name']}* видалено."
    else:
        text = "❌ Запис не знайдено."

    await callback.message.edit_text(
        text, 
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 До списку", callback_data="list_birthdays")]
        ])
    )
    await callback.answer()


# ─── Редагувати запис ─────────────────────────────────────────────────────────

@router.callback_query(F.data.startswith("edit_"))
async def cb_edit_birthday(callback: CallbackQuery) -> None:
    birthday_id = int(callback.data.removeprefix("edit_"))
    buttons = [
        [InlineKeyboardButton(text="👤 Ім'я", callback_data=f"edfield_{birthday_id}_name"),
         InlineKeyboardButton(text="📅 Дату", callback_data=f"edfield_{birthday_id}_date")],
        [InlineKeyboardButton(text="👥 Стосунки", callback_data=f"edfield_{birthday_id}_relation"),
         InlineKeyboardButton(text="🎯 Інтереси", callback_data=f"edfield_{birthday_id}_interests")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data=f"bday_{birthday_id}")]
    ]
    await callback.message.edit_text(
        "Що саме ти хочеш змінити?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edfield_"))
async def process_edit_field(callback: CallbackQuery, state: FSMContext) -> None:
    _, b_id_str, field = callback.data.split("_")
    birthday_id = int(b_id_str)
    
    await state.update_data(edit_id=birthday_id)
    
    if field == "name":
        await callback.message.edit_text("Введи нове *ім'я*:", parse_mode="Markdown")
        await state.set_state(EditBirthday.waiting_name)
    elif field == "date":
        await callback.message.edit_text("Введи нову *дату* (ДД.ММ):", parse_mode="Markdown")
        await state.set_state(EditBirthday.waiting_date)
    elif field == "relation":
        await callback.message.edit_text("Обери нові *стосунки*:", reply_markup=relation_keyboard())
        await state.set_state(EditBirthday.waiting_relation)
    elif field == "interests":
        await callback.message.edit_text("Введи нові *інтереси*:", parse_mode="Markdown")
        await state.set_state(EditBirthday.waiting_interests)
    
    await callback.answer()


@router.message(EditBirthday.waiting_name)
async def edit_name_handler(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await database.update_birthday(data["edit_id"], name=message.text.strip())
    await state.clear()
    await message.answer("✅ Ім'я оновлено!", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 До запису", callback_data=f"bday_{data['edit_id']}")]]))


@router.message(EditBirthday.waiting_date)
async def edit_date_handler(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    try:
        day, month = map(int, text.split("."))
        if not (1 <= month <= 12 and 1 <= day <= 31):
            raise ValueError()
        birth_date = f"{month:02d}-{day:02d}"
    except ValueError:
        await message.answer("❌ Невірний формат. Введи дату як *ДД.ММ*, наприклад: `15.03`", parse_mode="Markdown")
        return

    data = await state.get_data()
    await database.update_birthday(data["edit_id"], birth_date=birth_date)
    await state.clear()
    await message.answer("✅ Дату оновлено!", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 До запису", callback_data=f"bday_{data['edit_id']}")]]))


@router.callback_query(EditBirthday.waiting_relation, F.data.startswith("rel_"))
async def edit_relation_handler(callback: CallbackQuery, state: FSMContext) -> None:
    relation = callback.data.removeprefix("rel_")
    data = await state.get_data()
    await database.update_birthday(data["edit_id"], relation=relation)
    await state.clear()
    await callback.message.edit_text("✅ Стосунки оновлено!", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 До запису", callback_data=f"bday_{data['edit_id']}")]]))
    await callback.answer()


@router.message(EditBirthday.waiting_interests)
async def edit_interests_handler(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    interests = "" if text.lower() == "пропустити" else text
    data = await state.get_data()
    await database.update_birthday(data["edit_id"], interests=interests)
    await state.clear()
    await message.answer("✅ Інтереси оновлено!", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 До запису", callback_data=f"bday_{data['edit_id']}")]]))
