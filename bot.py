import asyncio
import logging
import random
from datetime import datetime
from zoneinfo import ZoneInfo

import aiosqlite
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup
from apscheduler.schedulers.asyncio import AsyncIOScheduler

BOT_TOKEN = "9280468028:AAHtf6jyOp9Tzer-0f1MERjPT6pfCTb9mx0"
CHAT_ID = -5591991461
ADMIN_ID = 5856857642
TZ = ZoneInfo("Europe/Moscow")
DB_PATH = "teya_bot.db"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

ALL_NAV_BUTTONS = {
    "✨ Сдать отчёт", "🏆 Мой прогресс и рейтинг", "🎯 Моя цель",
    "💡 Идеи и шпаргалки", "🎬 Идея для Reels", "📱 Идея для Stories",
    "📝 Идея для Поста", "🤫 Шпаргалка без страха", "⬅️ В главное меню",
}

PRAISES = [
    "Ты сегодня просто огонь! 🔥 +10 баллов зачислены. Пойду отмечу тебя в списке самых дисциплинированных.",
    "Есть контакт! ✨ +10 баллов в копилке. Обожаю, когда ты не откладываешь на «потом»!",
    "Умничка! 🤍 +10 баллов твои. Маленькие шаги каждый день делают большой результат.",
    "Записала! 🥂 +10 баллов за проявленность. Горжусь твоей регулярностью!",
    "Красота! ✨ +10 баллов начислены. Ты на шаг ближе к своей цели на эту неделю!",
    "Так держать! 🤍 +10 баллов уже на счету. Твоя аудитория точно чувствует эту энергию!",
]

REELS_IDEAS = [
    "Сними крупным планом, как наливаешь утренний кофе или зажигаешь свечу. Текст: *«3 привычки, которые возвращают меня в ресурс, когда совсем нет сил вести блог»*.",
    "Покажи процесс создания с нуля: пустой экран ноутбука -> готовый пост, или исходник фото -> красивая обработка. Люди обожают закулисье.",
    "Сними себя за привычным делом и напиши: *«Главная ошибка, из-за которой мои посты раньше никто не дочитывал»*.",
    "Склей 4–5 коротких кадров по 1,5 секунды из твоей недели под спокойную музыку. В описании напиши мини-итоги недели и главный инсайт.",
    "Текст на видео: *«Ожидание: для красивого блога нужна студия и профкамера. Реальность: свет от окна, штатив и 15 минут тишины»*.",
    "POV (вид от первого лица): как ты собираешься на прогулку или садишься за проект. Заголовок: *«Тот самый момент, когда перестаёшь ждать идеального понедельника»*.",
    "Красивый кадр природы, города или домашнего уюта + одна сильная фраза на экране, которая попала в тебя на этой неделе.",
    "Возьми самый частый вопрос, который тебе задают знакомые или подписчики, и ответь на него за 15 секунд простыми словами.",
    "Сними свой вечерний ритуал замедления после дня. Текст: *«Как я переключаю голову с режима „надо всё успеть“ в режим отдыха»*.",
    "Трансформация: кадр в домашней одежде с пучком -> переход рукой или щелчок -> готовый стильный образ. Подпись: *«Настроение: выходить из тени»*.",
    "Сядь перед камерой с чашкой чая и скажи одну честную мысль: *«Знаете, я долго откладывала это, потому что боялась осуждения…»*.",
    "Сними 5 красивых деталей вокруг себя: блики солнца, текстура свитера, страницы блокнота, питомец, ужин. Подпиши: *«Учиться замечать красоту в обычном дне»*.",
    "Поделись наблюдением о людях или своей сфере: *«Заметила одну вещь у всех, у кого получается расти без надрыва…»*.",
    "Поставь телефон на штатив и сними таймлапс (ускоренное видео), как наводишь порядок на столе, рисуешь или работаешь.",
    "Контраст настроения: кадр 1 задумчивая (*«Когда кажется, что ничего не успеваешь»*), кадр 2 с улыбкой (*«Вспоминаешь, зачем начинала, и делаешь шаг»*).",
    "Сними свою руку, пишущую в ежедневнике или iPad. Текст: *«5 вещей, от которых я отказалась в этом году, чтобы освободить время на себя»*.",
    "Покажи 3 любимых приложения на телефоне, которыми пользуешься каждый день для работы или жизни (сними экран крупным планом).",
    "Сними дорогу или вид из окна машины/кафе под трендовый спокойный звук. Текст: *«Напоминание для тех, кто сейчас сомневается в себе…»*.",
    "Разрушь главный миф в своей теме: *«Все говорят, что нужно [X], но на самом деле работает совсем другое»*.",
    "Сними распаковку любой красивой мелочи для дома, работы или съёмок — эстетичные распаковки всегда набирают просмотры.",
    ‎]
STORIES_IDEAS=[
    "Выложи два фото: уютный порядок и творческий хаос. Опрос: *«Какой вайб у тебя сегодня? 1 — Порядок / 2 — Творческий хаос»*.",
    "Сними 4 кадра дня без говорящей головы: утро (чашка/окно), процесс работы, прогулка или питомец, вечерний отдых. По одной фразе на кадр.",
    "Опубликуй эстетичное фото с окном вопросов: *«О чём тебе сейчас страшнее всего заявить в блоге? Напиши анонимно — разберём»*.",
    "Сфотографируй экран телефона или ноутбука в процессе работы. Подпись: *«Сколько времени у вас уходит на один пост? У меня сегодня — рекордные 20 минут»*.",
    "Выложи фото своей искренней реакции или детали настроения (погода за окном, плед) и поставь бегунок: *«Насколько вы сегодня заряжены?»*",
    "Поделись даже самой маленькой победой: выложила Reels, получила тёплый комментарий, разобралась с настройкой. Маленькие победы заряжают!",
    "Покажи вещь, которая порадовала тебя на этой неделе (для дома, красоты или работы), и честно расскажи, стоит ли она своих денег.",
    "Покажи исходник фото и результат после твоей любимой обработки с бегунком реакции 🔥 — люди любят видеть магию визуала.",
    "Загадай 3 факта о своих планах на выходные, один из которых — неправда. Пусть подписчики угадают в опросе.",
    "Сфотографируй обложку книги или кадр из сериала с парой строк, почему это цепляет. Попроси подписчиков накидать ответные рекомендации.",
]

POST_IDEAS = [
    "Карусель-знакомство (5–6 слайдов): *«5 неочевидных фактов обо мне, которые объясняют мой подход к жизни и работе»*.",
    "Пост-откровение: напиши честно о своём главном страхе в начале пути: *«Чего я боялась полгода назад и почему сейчас улыбаюсь»*.",
    "Карусель-подборка: собери 5 любимых находок недели (книги, приложения, сериалы, уютные мелочи) с кратким отзывом на каждый слайд.",
    "Пост-позиционирование: расскажи, кому и чем ты можешь помочь прямо сейчас, даже если сама ещё в процессе роста.",
    "Карусель-инструкция: разбей любую привычную задачу на 4 простых шага: *«Как я делаю [X] без стресса и выгорания»*.",
    "Пост-дискуссия: подними неоднозначную тему в твоей нише и спроси мнение читателей в конце: *«А на чьей стороне вы?»*",
    "Карусель-антисоветы: *«5 вещей, которые я точно больше не буду делать в своём блоге и жизни»* — такие посты отлично сохраняют.",
    "Пост-благодарность: напиши тёплый текст о людях, книгах или событиях, которые поддержали тебя в последнее время.",
    "Карусель «До / После в мышлении»: слайд 1 — *«Как я думала год назад vs Как смотрю на это сейчас»*. Далее 4 слайда с выводами.",
    "Пост-лайфхак: опиши один конкретный приём, который экономит тебе время, деньги или нервы каждый день.",
]

CHEATSHEETS = [
    "🤫 **Шпаргалка против страха камеры:**\nНе пытайся записать идеальный дубль на 1 минуту. Запиши 3 коротких кружочка или сторис по 10 секунд, представляя, что рассказываешь это близкой подруге за чаем.",
    "🎯 **Шпаргалка по заголовкам (хукам):**\nЗамени скучное *«Как я планирую день»* на цепляющее: *«Перестала писать списки из 20 дел — и вот что изменилось за неделю»*.",
    "💡 **Шпаргалка для сторителлинга:**\nИспользуй формулу **«Контраст»**: 1 сторис — проблема или тупик, 2 — поворотный момент (что попробовала), 3 — вывод и вопрос к подписчикам.",
    "🎯 **Шпаргалка по удержанию внимания в Reels:**\nВ первых 2 секундах обязательно меняй план или добавляй движение в кадр (взяла чашку, открыла блокнот, поправила волосы) — это останавливает скролл.",
    "🤫 **Шпаргалка: что снимать, когда ничего не происходит:**\nСними 3 вещи, которые попались на глаза прямо сейчас: свет на стене, любимую кружку и одну мысль, которая крутится в голове.",
    "🎯 **Шпаргалка по описанию под Reels:**\nНе оставляй описание пустым! Напиши 3–4 коротких абзаца, которые раскрывают мысль из видео, и в конце добавь призыв: *«Сохрани, чтобы не потерять»*.",
]
def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✨ Сдать отчёт")],
            [KeyboardButton(text="🏆 Мой прогресс и рейтинг"), KeyboardButton(text="🎯 Моя цель")],
            [KeyboardButton(text="💡 Идеи и шпаргалки")],
        ],
        resize_keyboard=True,
    )

def ideas_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎬 Идея для Reels"), KeyboardButton(text="📱 Идея для Stories")],
            [KeyboardButton(text="📝 Идея для Поста"), KeyboardButton(text="🤫 Шпаргалка без страха")],
            [KeyboardButton(text="⬅️ В главное меню")],
        ],
        resize_keyboard=True,
    )

class RegState(StatesGroup):
    name = State()
    insta = State()
    goal = State()

class ReportState(StatesGroup):
    waiting_report = State()

class GoalState(StatesGroup):
    waiting_new_goal = State()

def today_str() -> str:
    return datetime.now(TZ).strftime("%Y-%m-%d")

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, name TEXT, insta TEXT, goal TEXT, points INTEGER DEFAULT 0)")
        await db.execute("CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, report_date TEXT, content TEXT)")
        await db.commit()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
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
    if message.chat.type != "private":
        return
    await state.set_state(ReportState.waiting_report)
    await message.answer("Присылай ссылку на пост/Reels, скриншот сторис или пару слов о том, что сделала сегодня 🤍")

@router.message(F.text == "🏆 Мой прогресс и рейтинг")
async def show_rating(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT name, insta, points FROM users ORDER BY points DESC LIMIT 10")
        top = await cur.fetchall()
        cur_me = await db.execute("SELECT points FROM users WHERE user_id = ?", (message.from_user.id,))
        me = await cur_me.fetchone()
    pts = me[0] if me else 0
    lines = [f"Твои баллы: **{pts}** ✨\n\n🏆 **Топ участниц CONTENT MOOD:**"] + [f"{i}. {n} ({inst}) — **{p} б.**" for i, (n, inst, p) in enumerate(top, 1)]
    await message.answer("\n".join(lines), parse_mode="Markdown", reply_markup=main_menu())

@router.message(F.text == "🎯 Моя цель")
async def show_goal(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT goal FROM users WHERE user_id = ?", (message.from_user.id,))
        row = await cur.fetchone()
    await state.set_state(GoalState.waiting_new_goal)
    await message.answer(f"Твоя цель: **«{row[0] if row else 'Не задана'}»**\nНапиши новую цель, если хочешь обновить 🤍", parse_mode="Markdown")

@router.message(F.text == "💡 Идеи и шпаргалки")
async def open_ideas_menu(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
    await message.answer("Выбирай формат, для которого нужно вдохновение прямо сейчас 🤍:", reply_markup=ideas_menu())

@router.message(F.text == "🎬 Идея для Reels")
async def idea_reels(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
    await message.answer(f"🎬 **Идея для Reels от Теи:**\n\n{random.choice(REELS_IDEAS)}\n\n_Нажми кнопку ещё раз для новой идеи!_ 🤍", parse_mode="Markdown", reply_markup=ideas_menu())

@router.message(F.text == "📱 Идея для Stories")
async def idea_stories(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
    await message.answer(f"📱 **Идея для Stories от Теи:**\n\n{random.choice(STORIES_IDEAS)}\n\n_Нажми кнопку ещё раз для новой идеи!_ 🤍", parse_mode="Markdown", reply_markup=ideas_menu())

@router.message(F.text == "📝 Идея для Поста")
async def idea_post(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
    await message.answer(f"📝 **Идея для Поста от Теи:**\n\n{random.choice(POST_IDEAS)}\n\n_Нажми кнопку ещё раз для новой идеи!_ 🤍", parse_mode="Markdown", reply_markup=ideas_menu())

@router.message(F.text == "🤫 Шпаргалка без страха")
async def idea_cheat(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
    await message.answer(f"{random.choice(CHEATSHEETS)}\n\n_Нажми кнопку ещё раз для следующей шпаргалки!_ 🤍", parse_mode="Markdown", reply_markup=ideas_menu())

@router.message(F.text == "⬅️ В главное меню")
async def back_to_main(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return
    await state.clear()
    await message.answer("Возвращаемся в главное меню 🤍", reply_markup=main_menu())

@router.message(ReportState.waiting_report)
async def save_report(message: Message, state: FSMContext):
    if message.text in ALL_NAV_BUTTONS:
        await state.clear()
        return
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

@router.message(GoalState.waiting_new_goal)
async def update_goal(message: Message, state: FSMContext):
    if message.text in ALL_NAV_BUTTONS:
        await state.clear()
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET goal = ? WHERE user_id = ?", (message.text.strip(), message.from_user.id))
        await db.commit()
    await state.clear()
    await message.answer("Обновила твою цель! ✨", reply_markup=main_menu())

@router.message(Command("reset_week"))
async def reset_week(message: Message):
    if message.from_user.id != ADMIN_ID:
        return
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
        except Exception:
            pass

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





