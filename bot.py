import asyncio, logging, random
from datetime import datetime
from zoneinfo import ZoneInfo
import aiosqlite
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup
from apscheduler.schedulers.asyncio import AsyncIOScheduler

BOT_TOKEN = "9280468028:AAEMg2BDhpT5iFSNlQPmdF28z1kwk__6Bac"
CHAT_ID = -5591991461
ADMIN_ID = 5856857642

TZ = ZoneInfo("Europe/Moscow")

DB_PATH = "teya_bot.db"
logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
router = Router()
dp.include_router(router)

class RegState(StatesGroup):
    name = State()
    insta = State()
    goal = State()

class ReportState(StatesGroup):
    waiting_report = State()

class GoalState(StatesGroup):
    waiting_new_goal = State()

PRAISES = [
    "Умничка! 🤍 Записала твой отчёт и начислила +10 баллов. Ещё один шаг к регулярности без стресса!",
    "Есть контакт! ✨ +10 баллов в твоей копилке. Горжусь тем, что ты делаешь это в своём ритме!",
    "Супер, отчёт принят! 🥂 +10 баллов твои. Маленькие шаги каждый день дают самый крутой результат.",
    "Ты сегодня просто огонь! 🔥 +10 баллов зачислены. Пойду отмечу тебя в списке самых дисциплинированных.",
]

IDEAS_TEXT = (
    "📌 **Шпаргалка от Теи: что выложить, если в голове пусто**\n\n"
    "1. **Эстетика момента:** Сними 3 коротких кадра своего утра, кофе или рабочего стола и напиши 2 строчки о своём настроении сегодня.\n"
    "2. **Честно без фильтров:** Расскажи в сторис или посте, чего ты больше всего боялась перед стартом блога и почему всё-таки решилась.\n"
    "3. **Карусель из галереи:** Собери 3–4 красивых кадра за последнюю неделю с подписью: «Маленькие моменты, которые я чуть не забыла оставить здесь».\n"
    "4. **Любимая находка:** Покажи вещь, приложение или ритуал, без которых не проходит твой день, и спроси у аудитории, как у них.\n\n"
    "🛠 **Чем пользуемся:** CapCut для видео, Canva и Pinterest для вдохновения.\n"
    "Не стремись к идеалу — просто сделай один маленький шаг сегодня 🤍"
)

def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✨ Сдать отчёт")],
            [KeyboardButton(text="🏆 Мой прогресс и рейтинг"), KeyboardButton(text="🎯 Моя цель")],
            [KeyboardButton(text="💡 Идеи и шпаргалки")],
        ],
        resize_keyboard=True,
    )

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, name TEXT, insta TEXT, goal TEXT, points INTEGER DEFAULT 0)")
        await db.execute("CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, report_date TEXT, content TEXT)")
        await db.commit()

def today_str():
    return datetime.now(TZ).strftime("%Y-%m-%d")
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    if message.chat.type != "private": return
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT name FROM users WHERE user_id = ?", (message.from_user.id,))
        row = await cur.fetchone()
    if row:
        await message.answer(f"С возвращением, {row[0]}! 🤍 Я на месте и готова записывать твои успехи.", reply_markup=main_menu())
        return
    await state.set_state(RegState.name)
    await message.answer("Привет! Я **Тея** — твой уютный помощник в клубе **CONTENT MOOD** 🤍\n\nДавай познакомимся! Как тебя зовут?", parse_mode="Markdown")

@router.message(RegState.name)
async def reg_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await state.set_state(RegState.insta)
    await message.answer("Очень приятно! ✨ Напиши свой ник в Instagram (например, `@твой_ник`):")

@router.message(RegState.insta)
async def reg_insta(message: Message, state: FSMContext):
    await state.update_data(insta=message.text.strip())
    await state.set_state(RegState.goal)
    await message.answer("Супер! Какая у тебя **главная цель на эту неделю**?", parse_mode="Markdown")

@router.message(RegState.goal)
async def reg_goal(message: Message, state: FSMContext):
    data = await state.get_data()
    goal = message.text.strip()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO users VALUES (?, ?, ?, ?, 0)", (message.from_user.id, data["name"], data["insta"], goal))
        await db.commit()
    await state.clear()
    await message.answer(f"Всё записала, {data['name']}! 🥂\nТвоя цель: **{goal}**\nЖми **«✨ Сдать отчёт»**, когда выложишь контент!", reply_markup=main_menu(), parse_mode="Markdown")

@router.message(F.text == "✨ Сдать отчёт")
async def ask_report(message: Message, state: FSMContext):
    if message.chat.type != "private": return
    await state.set_state(ReportState.waiting_report)
    await message.answer("Присылай ссылку на пост/Reels, скриншот сторис или пару слов о том, что сделала сегодня 🤍")

@router.message(ReportState.waiting_report)
async def save_report(message: Message, state: FSMContext):
    uid, d_now = message.from_user.id, today_str()
    info = message.text or message.caption or "[Фото / Скриншот]"
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT id FROM reports WHERE user_id = ? AND report_date = ?", (uid, d_now))
        already = await cur.fetchone()
        await db.execute("INSERT INTO reports (user_id, report_date, content) VALUES (?, ?, ?)", (uid, d_now, info))
        if not already:
            await db.execute("UPDATE users SET points = points + 10 WHERE user_id = ?", (uid,))
            reply = random.choice(PRAISES)
        else:
            reply = "Дополнительный отчёт сохранила! 🤍 Баллы за сегодня уже начислены, но ты умничка!"
        await db.commit()
    await state.clear()
    await message.answer(reply, reply_markup=main_menu())

@router.message(F.text == "🏆 Мой прогресс и рейтинг")
async def show_rating(message: Message):
    if message.chat.type != "private": return
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT name, insta, points FROM users ORDER BY points DESC LIMIT 10")
        top = await cur.fetchall()
        cur_me = await db.execute("SELECT points FROM users WHERE user_id = ?", (message.from_user.id,))
        me = await cur_me.fetchone()
    pts = me[0] if me else 0
    lines = [f"Твои баллы: **{pts}** ✨\n\n🏆 **Топ участниц CONTENT MOOD:**"] + [f"{i}. {n} ({inst}) — **{p} б.**" for i, (n, inst, p) in enumerate(top, 1)]
    await message.answer("\n".join(lines), parse_mode="Markdown")

@router.message(F.text == "🎯 Моя цель")
async def show_goal(message: Message, state: FSMContext):
    if message.chat.type != "private": return
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT goal FROM users WHERE user_id = ?", (message.from_user.id,))
        row = await cur.fetchone()
    await state.set_state(GoalState.waiting_new_goal)
    await message.answer(f"Твоя цель: **«{row[0] if row else 'Не задана'}»**\nНапиши новую цель, если хочешь обновить 🤍", parse_mode="Markdown")

@router.message(GoalState.waiting_new_goal)
async def update_goal(message: Message, state: FSMContext):
    if message.text in ["✨ Сдать отчёт", "🏆 Мой прогресс и рейтинг", "🎯 Моя цель", "💡 Идеи и шпаргалки"]:
        await state.clear()
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET goal = ? WHERE user_id = ?", (message.text.strip(), message.from_user.id))
        await db.commit()
    await state.clear()
    await message.answer("Обновила твою цель! ✨", reply_markup=main_menu())

@router.message(F.text == "💡 Идеи и шпаргалки")
async def show_ideas(message: Message):
    if message.chat.type == "private":
        await message.answer(IDEAS_TEXT, parse_mode="Markdown")

@router.message(Command("reset_week"))
async def reset_week(message: Message):
    if message.from_user.id != ADMIN_ID: return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET points = 0")
        await db.execute("DELETE FROM reports")
        await db.commit()
    await message.answer("Баллы обнулены! Готовы к новой неделе 🥂")

async def send_evening_reminders():
    d_now = today_str()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id, name FROM users WHERE user_id NOT IN (SELECT user_id FROM reports WHERE report_date = ?)", (d_now,))
        lazy = await cur.fetchall()
    for uid, name in lazy:
        try:
            await bot.send_message(uid, f"{name}, мягкий вечерний пинг от Теи 🤍 Не забудь нажать «✨ Сдать отчёт» за сегодня!", reply_markup=main_menu())
        except Exception: pass

async def send_daily_summary():
    d_now = today_str()
    async with aiosqlite.connect(DB_PATH) as db:
        cur_d = await db.execute("SELECT DISTINCT u.name, u.insta FROM users u JOIN reports r ON u.user_id = r.user_id WHERE r.report_date = ?", (d_now,))
        done = await cur_d.fetchall()
        cur_t = await db.execute("SELECT name, points FROM users ORDER BY points DESC LIMIT 5")
        top = await cur_t.fetchall()
    d_txt = "\n".join([f"• {n} ({inst})" for n, inst in done]) if done else "Сегодня пока без отчётов 🤍"
    t_txt = "\n".join([f"{i}. {n} — **{p} б.**" for i, (n, p) in enumerate(top, 1)])
    await bot.send_message(CHAT_ID, f"🌙 **Итоги дня | CONTENT MOOD**\n\n✨ **Сегодня сдали отчёт:**\n{d_txt}\n\n🏆 **Топ-5 недели:**\n{t_txt}", parse_mode="Markdown")

async def main():
    await init_db()
    sch = AsyncIOScheduler(timezone=TZ)
    sch.add_job(send_evening_reminders, "cron", hour=20, minute=0)
    sch.add_job(send_daily_summary, "cron", hour=22, minute=0)
    sch.start()
    logging.info("Тея запущена!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
