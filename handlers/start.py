from aiogram import Router, F  # type: ignore
from aiogram.filters import CommandStart  # type: ignore
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton  # type: ignore

router = Router()


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Додати запис", callback_data="add_birthday")],
        [InlineKeyboardButton(text="📋 Мій список (Перегляд/Редагування)", callback_data="list_birthdays")],
        [InlineKeyboardButton(text="🎁 Ідеї подарунків (AI)", callback_data="ai_gifts_menu")]
    ])


def main_reply_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Головне меню")]],
        resize_keyboard=True,
        persistent=True
    )


@router.message(CommandStart())
@router.message(F.text == "📱 Головне меню")
async def cmd_start(message: Message) -> None:
    await message.answer(
        "🎂 *Головне меню*\n\n"
        "Обери дію нижче:",
        reply_markup=main_menu_keyboard(),
        parse_mode="Markdown",
    )
    # Відправляємо ReplyKeyboard один раз при старті, щоб вона закріпилася
    if message.text == "/start":
        await message.answer("Пиши тут👇", reply_markup=main_reply_keyboard())
