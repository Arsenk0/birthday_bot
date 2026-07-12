import google.generativeai as genai  # type: ignore
from config import GEMINI_API_KEY  # type: ignore

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.5-flash")

BUDGET_LABELS = {
    "low": "до 500 грн",
    "mid": "500–2000 грн",
    "high": "від 2000 грн",
}


async def get_gift_ideas(name: str, relation: str, interests: str, budget_key: str) -> str:
    """
    Генерує ідеї подарунків через Gemini API.
    budget_key: 'low' | 'mid' | 'high'
    """
    budget_label = BUDGET_LABELS.get(budget_key, "до 500 грн")
    interests_text = interests.strip() if interests.strip() else "без особливих вподобань"

    prompt = f"""Ти помічник для вибору подарунків. Відповідай лише українською мовою.

Мені потрібно обрати подарунок для {relation} на ім'я {name}.
Бюджет: {budget_label}.
Інтереси / хобі: {interests_text}.

Запропонуй рівно 5 ідей подарунків. Для кожної ідеї вкажи:
- саму ідею (1-2 речення)
- чому це підійде для цієї людини
- орієнтовну ціну в межах бюджету

Форматуй відповідь так:
🎁 *Ідея 1: [Назва]*
[Опис ідеї та чому підходить]
💸 Ціна: ~[ціна] грн

і так далі для кожної ідеї. Наприкінці додай коротку пораду щодо вибору."""

    try:
        import asyncio
        response = await asyncio.to_thread(model.generate_content, prompt)
        return response.text
    except Exception as e:
        error_msg = str(e)
        if "API key not valid" in error_msg or "API_KEY_INVALID" in error_msg:
            return "❌ Недійсний API ключ Gemini. Будь ласка, перевірте `.env` файл."
        return f"❌ Виникла помилка при зверненні до AI.\nДеталі: `{error_msg}`"
