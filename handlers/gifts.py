from aiogram import Router, F  # type: ignore
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton  # type: ignore
from aiogram.fsm.context import FSMContext  # type: ignore
from aiogram.fsm.state import State, StatesGroup  # type: ignore
from aiogram.filters import Command  # type: ignore

import database  # type: ignore
import gemini  # type: ignore
from handlers.start import main_menu_keyboard  # type: ignore

router = Router()

BUDGET_OPTIONS = [
    ("💰 до 500 грн", "low"),
    ("💰💰 500–2000 грн", "mid"),
    ("💰💰💰 від 2000 грн", "high"),
]


class GiftFlow(StatesGroup):
    waiting_budget = State()


def budget_keyboard(birthday_id: int) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=label, callback_data=f"budget_{birthday_id}_{key}")]
        for label, key in BUDGET_OPTIONS
    ]
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="to_main_menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


async def send_gift_prompt(bot, chat_id: int, record: dict) -> None:
    """Надсилає повідомлення з вибором бюджету для конкретного іменинника."""
    month, day = map(int, record["birth_date"].split("-"))
    await bot.send_message(
        chat_id,
        f"🎁 *Підберемо подарунок для {record['name']}?*\n\n"
        f"👤 {record['relation']} • {day:02d}.{month:02d}\n"
        f"На який бюджет розраховуємо?",
        reply_markup=budget_keyboard(record["id"]),
        parse_mode="Markdown",
    )


@router.callback_query(F.data.startswith("budget_"))
async def process_budget(callback: CallbackQuery) -> None:
    """Обробляє вибір бюджету та запитує ідеї у Gemini."""
    _, birthday_id_str, budget_key = callback.data.split("_", 2)
    birthday_id = int(birthday_id_str)

    record = await database.get_by_id(birthday_id)
    if not record:
        await callback.message.edit_text("❌ Запис не знайдено.")
        await callback.answer()
        return

    await callback.message.edit_text(
        f"⏳ Генерую ідеї подарунків для *{record['name']}*...",
        parse_mode="Markdown",
    )

    ideas = await gemini.get_gift_ideas(
        name=record["name"],
        relation=record["relation"],
        interests=record["interests"],
        budget_key=budget_key,
    )

    await callback.message.answer(
        f"🎁 *Ідеї подарунків для {record['name']}:*\n\n{ideas}",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📱 До головного меню", callback_data="to_main_menu")]
        ])
    )
    await callback.answer()


@router.message(Command("gifts"))
async def cmd_gifts(message: Message) -> None:
    """
    /gifts — показати список іменинників для вибору та генерації ідей.
    /gifts <ім'я> — одразу для конкретної людини.
    """
    parts = message.text.strip().split(maxsplit=1)
    name_query = parts[1].strip() if len(parts) > 1 else None

    if name_query:
        record = await database.get_by_name(user_id=message.from_user.id, name=name_query)
        if not record:
            await message.answer(f"❌ Не знайдено запис з ім'ям *{name_query}*.", parse_mode="Markdown")
            return
        await send_gift_prompt(message.bot, message.chat.id, record)
    else:
        records = await database.get_all(user_id=message.from_user.id)
        if not records:
            await message.answer("📋 У тебе немає записів. Додай через /start")
            return

        buttons = []
        for r in records:
            month, day = map(int, r["birth_date"].split("-"))
            buttons.append([
                InlineKeyboardButton(
                    text=f"🎁 {r['name']} ({day:02d}.{month:02d})",
                    callback_data=f"giftpick_{r['id']}",
                )
            ])
        buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="to_main_menu")])

        await message.answer(
            "🎁 Для кого підберемо подарунок?",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        )


@router.callback_query(F.data.startswith("giftpick_"))
async def process_giftpick(callback: CallbackQuery) -> None:
    birthday_id = int(callback.data.removeprefix("giftpick_"))
    record = await database.get_by_id(birthday_id)
    if not record:
        await callback.message.edit_text("❌ Запис не знайдено.")
        await callback.answer()
        return
    await callback.message.edit_text(
        f"💰 На який бюджет розраховуємо для *{record['name']}*?",
        reply_markup=budget_keyboard(record["id"]),
        parse_mode="Markdown",
    )
    await callback.answer()


@router.callback_query(F.data == "ai_gifts_menu")
async def cb_ai_gifts_menu(callback: CallbackQuery) -> None:
    records = await database.get_all(user_id=callback.from_user.id)
    if not records:
        await callback.message.edit_text(
            "📋 У тебе немає записів. Спочатку додай їх у головному меню.",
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
                text=f"🎁 {r['name']} ({day:02d}.{month:02d})",
                callback_data=f"giftpick_{r['id']}",
            )
        ])
    buttons.append([InlineKeyboardButton(text="🔙 Назад", callback_data="to_main_menu")])

    await callback.message.edit_text(
        "🎁 Для кого підберемо подарунок?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
    )
    await callback.answer()

