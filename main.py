import telebot
import random
import time
from telebot import types

# === НАСТРОЙКИ БОТА ===
TOKEN = '8644756608:AAH81LL5OHG3Ej1aWNaCOlEMYjhL3kLZM2g'
ADMIN_ID = 7730160986

bot = telebot.TeleBot(TOKEN)

users_db = {}

def get_user(user_id, username="Игрок"):
    if user_id not in users_db:
        users_db[user_id] = {"balance": 100, "username": username}
    return users_db[user_id]

def is_chat(message):
    if message.chat.type in ['group', 'supergroup']:
        return True
    bot.reply_to(message, "❌ Играть можно только в групповом чате! Добавьте меня в группу.")
    return False

@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id != ADMIN_ID: return
    text = "👑 **Админ-панель**\n\nКоманды:\n`/give [ID] [сумма]` — выдать звезды\n`/myid` — узнать ID"
    bot.reply_to(message, text, parse_mode="Markdown")

@bot.message_handler(commands=['myid'])
def my_id(message):
    bot.reply_to(message, f"Твой ID: `{message.from_user.id}`", parse_mode="Markdown")

@bot.message_handler(commands=['give'])
def give_stars(message):
    if message.from_user.id != ADMIN_ID: return
    try:
        parts = message.text.split()
        target_id = int(parts[1])
        amount = int(parts[2])
        user = get_user(target_id)
        user["balance"] += amount
        bot.reply_to(message, f"✅ Выдано {amount} ⭐️. Новый баланс: {user['balance']} ⭐️")
    except Exception:
        bot.reply_to(message, "Ошибка. Пример: `/give 123456789 50`")

@bot.message_handler(func=lambda msg: msg.text and msg.text.lower().startswith(('футбол', 'баскетбол', 'кубы')))
def play_dice_games(message):
    if not is_chat(message): return
    parts = message.text.split()
    if len(parts) < 2:
        bot.reply_to(message, "⚠️ Напишите ставку. Пример: `Футбол 10`")
        return
    game_type = parts[0].lower()
    try:
        bet = int(parts[1])
        if bet <= 0: raise ValueError
    except ValueError:
        bot.reply_to(message, "❌ Ставка должна быть числом больше нуля.")
        return

    user = get_user(message.from_user.id, message.from_user.first_name)
    if user["balance"] < bet:
        bot.reply_to(message, f"❌ Недостаточно звёзд! Баланс: {user['balance']} ⭐️")
        return

    user["balance"] -= bet
    emoji_map = {'футбол': '⚽', 'баскетбол': '🏀', 'кубы': '🎲'}
    bot_msg = bot.send_dice(message.chat.id, emoji=emoji_map[game_type])
    value = bot_msg.dice.value
    time.sleep(4)

    win = False
    if game_type == 'футбол' and value in: win = True
    elif game_type == 'баскетбол' and value in: win = True
    elif game_type == 'кубы':
        choice = parts[2].lower() if len(parts) > 2 else "чет"
        if (choice in ['чет', 'четное'] and value % 2 == 0) or (choice in ['нечет', 'нечетное'] and value % 2 != 0): win = True

    if win:
        payout = int(bet * 1.7)
        user["balance"] += payout
        bot.reply_to(message, f"🎉 **Выигрыш!**\nВыплата: {payout} ⭐️\nБаланс: {user['balance']} ⭐️", parse_mode="Markdown")
    else:
        bot.reply_to(message, f"😔 **Проигрыш.**\nПотеряно: {bet} ⭐️\nБаланс: {user['balance']} ⭐️", parse_mode="Markdown")

@bot.message_handler(func=lambda msg: msg.text and msg.text.lower().startswith('мины'))
def start_mines(message):
    if not is_chat(message): return
    parts = message.text.split()
    if len(parts) < 3:
        bot.reply_to(message, "⚠️ Пример: `Мины 10 5` (10 — ставка, 5 — мины)")
        return
    try:
        bet = int(parts[1])
        mines_count = int(parts[2])
        if bet <= 0 or not (1 <= mines_count <= 24): raise ValueError
    except ValueError:
        bot.reply_to(message, "❌ Ошибка в ставке или минах (1-24).")
        return

    user = get_user(message.from_user.id, message.from_user.first_name)
    if user["balance"] < bet:
        bot.reply_to(message, f"❌ Нет звёзд! Баланс: {user['balance']} ⭐️")
        return
    user["balance"] -= bet

    grid = [0] * 25
    for idx in random.sample(range(25), mines_count): grid[idx] = 1

    markup = types.InlineKeyboardMarkup(row_width=5)
    buttons = []
    grid_str = "".join(map(str, grid))
    for i in range(25):
        buttons.append(types.InlineKeyboardButton("❓", callback_data=f"m_{i}_{bet}_{mines_count}_1_{grid_str}"))
    markup.add(*buttons)
    markup.add(types.InlineKeyboardButton("💰 Забрать деньги", callback_data=f"t_{bet}_{mines_count}_0"))
    bot.reply_to(message, f"💣 **Мины!** Ставка: {bet} | Мин: {mines_count}", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith(('m_', 't_')))
def callback_mines(call):
    data = call.data.split('_')
    action = data[0]
    if action == 'm':
        cell_idx, bet, mines_count, step, grid_str = int(data[1]), int(data[2]), int(data[3]), int(data[4]), data[5]
        grid = [int(x) for x in grid_str]
        user = get_user(call.from_user.id)
        if grid[cell_idx] == 1:
            markup = types.InlineKeyboardMarkup(row_width=5)
            buttons = [types.InlineKeyboardButton("💥" if i == cell_idx else ("💣" if grid[i] == 1 else "🟩"), callback_data="dead") for i in range(25)]
            markup.add(*buttons)
            bot.edit_message_text(f"💥 **Взрыв!** Потеряно: {bet} ⭐️", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)
            return
        grid[cell_idx] = 2
        current_win = int(bet * (1 + (step * (mines_count / 10))))
        markup = types.InlineKeyboardMarkup(row_width=5)
        new_str = "".join(map(str, grid))
        buttons = [types.InlineKeyboardButton("🟩" if grid[i] == 2 else "❓", callback_data=f"m_{i}_{bet}_{mines_count}_{step+1}_{new_str}") for i in range(25)]
        markup.add(*buttons)
        markup.add(types.InlineKeyboardButton(f"💰 Забрать {current_win} ⭐️", callback_data=f"t_{bet}_{mines_count}_{step}"))
        bot.edit_message_text(f"💎 Открыто! Текущий приз: {current_win} ⭐️", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)
    elif action == 't':
        bet, mines_count, step = int(data[1]), int(data[2]), int(data[3])
        user = get_user(call.from_user.id)
        if step == 0: return
        final_win = int(bet * (1 + (step * (mines_count / 10))))
        user["balance"] += final_win
        bot.edit_message_text(f"💰 **Забрали выигрыш!** Начислено: {final_win} ⭐️", chat_id=call.message.chat.id, message_id=call.message.message_id)

bot.infinity_polling()
