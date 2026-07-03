import math
import logging
import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder

# Конфигурация
BOT_TOKEN = "8939604432:AAH2t0VIsWGVumu33c4em5HsHXWVtid_YHM"
ADMIN_ID = 5599671369        

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

class RobuxCalculater(StatesGroup):
    waiting_for_amount = State()
    waiting_for_link = State()
    waiting_for_receipt = State()

@dp.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    await message.answer("👋 Привет! Введи количество робуксов, которое ты хочешь купить:")
    await state.set_state(RobuxCalculater.waiting_for_amount)

@dp.message(RobuxCalculater.waiting_for_amount, F.text)
async def process_amount(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Пожалуйста, введи только число цифрами (например, 100):")
        return

    robux_clean = int(message.text)
    # Считаем сколько нужно поставить в геймпассе (с комиссией Roblox 30%)
    robux_with_fee = math.ceil(robux_clean / 0.7)
    
    # Считаем стоимость в тенге по курсу 1 робукс = 4.4 ₸
    price_kzt = round(robux_clean * 4.4, 2)

    await state.update_data(clean=robux_clean, with_fee=robux_with_fee, price_kzt=price_kzt)

    await message.answer(
        f"💰 Чтобы чистыми пришло **{robux_clean} R$**, выстави цену в геймпассе: **{robux_with_fee} R$**\n\n"
        f"🔗 **Ссылка на создание геймпасса:**\nhttps://create.roblox.com/dashboard/creations\n\n"
        f"💵 **Стоимость к оплате:** {price_kzt} ₸ (курс 1 R$ = 4.4 ₸)\n"
        f"💳 **Способ оплаты:** Карта\n\n"
        f"Создай геймпасс, установи цену {robux_with_fee} и пришли мне ссылку на готовый геймпасс 👇"
    )
    await state.set_state(RobuxCalculater.waiting_for_link)

@dp.message(RobuxCalculater.waiting_for_link, F.text)
async def process_link(message: types.Message, state: FSMContext):
    gamepass_link = message.text.strip()
    
    if not (gamepass_link.startswith("http://") or gamepass_link.startswith("https://")):
        await message.answer("Это не похоже на ссылку. Отправь правильную ссылку на геймпасс:")
        return
    
    await state.update_data(link=gamepass_link)
    
    user_data = await state.get_data()
    price_kzt = user_data['price_kzt']
    
    await message.answer(
        f"💳 Оплата производится на карту.\n"
        f"Сумма к переводу: **{price_kzt} ₸**\n\n"
        f"⚠️ **Обязательно** переведи деньги, сделай скриншот чека перевода и **отправь фото чека сюда в бот** 👇"
    )
    await state.set_state(RobuxCalculater.waiting_for_receipt)

@dp.message(RobuxCalculater.waiting_for_receipt, F.photo | F.document)
async def process_receipt(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    robux_clean = user_data['clean']
    robux_with_fee = user_data['with_fee']
    gamepass_link = user_data['link']
    price_kzt = user_data['price_kzt']
    
    user = message.from_user
    if user.username:
        user_mention = f"[{user.full_name} (@{user.username})](tg://user?id={user.id})"
    else:
        user_mention = f"[{user.full_name}](tg://user?id={user.id})"

    admin_msg = (
        f"🔔 <b>Новый заказ робуксов!</b>\n\n"
        f"👤 Покупатель: {user_mention}\n"
        f"💰 Чистыми: <b>{robux_clean} R$</b>\n"
        f"📈 В геймпассе: <b>{robux_with_fee} R$</b>\n"
        f"💵 Сумма оплаты: <b>{price_kzt} ₸</b>\n"
        f"🔗 Ссылка: {gamepass_link}\n"
        f"🧾 Чек прикреплен ниже 👇"
    )

    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(
        text="✅ Подтвердить оплату и выдать",
        callback_data=f"confirm_{user.id}_{robux_clean}"
    ))

    try:
        if message.photo:
            photo_id = message.photo[-1].file_id
            await bot.send_photo(chat_id=ADMIN_ID, photo=photo_id, caption=admin_msg, parse_mode="HTML", reply_markup=builder.as_markup())
        elif message.document:
            doc_id = message.document.file_id
            await bot.send_document(chat_id=ADMIN_ID, document=doc_id, caption=admin_msg, parse_mode="HTML", reply_markup=builder.as_markup())
            
        client_response = (
            "📥 **Ваш заказ и чек успешно приняты!**\n\n"
            "⏳ Мы проверяем поступление средств. После успешной обработки оплаты мы сразу сообщим вам и выдадим ваши робуксы!\n\n"
            "Спасибо за заказ! ✨"
        )
        await message.answer(client_response, parse_mode="Markdown")
    except Exception:
        await message.answer("❌ Ошибка отправки. Убедись, что администратор запустил бота.")
    
    await state.clear()
    await message.answer("\nЕсли нужно сделать новый заказ, просто напиши сумму робуксов:")
    await state.set_state(RobuxCalculater.waiting_for_amount)

@dp.callback_query(F.data.startswith("confirm_"))
async def handle_confirmation(callback: types.CallbackQuery):
    data_parts = callback.data.split("_")
    user_id = int(data_parts[1])
    robux_clean = data_parts[2]

    success_msg = (
        "🎉 **Отличные новости!**\n\n"
        f"✅ Ваша оплата успешно обработана и подтверждена!\n"
        f"📦 **{robux_clean} R$** отправлены на ваш аккаунт (обычно Roblox зачисляет их на баланс в течение 3-5 дней).\n\n"
        "Приятной игры! Будем рады видеть вас снова 🤝"
    )

    try:
        await bot.send_message(chat_id=user_id, text=success_msg, parse_mode="Markdown")
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.reply(f"🟢 **Успешно!** Покупатель уведомлен о зачислении {robux_clean} R$.")
        await callback.answer("Оплата подтверждена!")
    except Exception:
        await callback.answer("Не удалось отправить сообщение пользователю.", show_alert=True)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
