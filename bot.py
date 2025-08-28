import logging
import pandas as pd
from datetime import datetime, timedelta
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from telegram.ext import JobQueue
import pytz
import os
from dotenv import load_dotenv

# Загрузка переменных окружения (для Railway)
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN", "8263275241:AAFmQWW5OpEvLSkuqk5cHaJPy-5ZEMF23vE")
CHAT_ID = int(os.getenv("CHAT_ID", "445112944"))

# Логирование для отладки
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Загружаем даты из CSV-файла
try:
    df = pd.read_csv("dates.csv")
    df = df.astype(str)
except FileNotFoundError:
    logger.error("Файл dates.csv не найден. Убедитесь, что он в той же папке.")
    df = pd.DataFrame(columns=["Имя", "ДР", "Годовщина"])

# Функция для сохранения DataFrame в CSV-файл
def save_data():
    global df
    df.to_csv("dates.csv", index=False)

# Общая функция для проверки событий за определенный период
def get_events_in_period(days_ahead):
    today = datetime.now(pytz.timezone("Europe/Moscow")).date()
    reminders = []
    
    for _, row in df.iterrows():
        name = row["Имя"]
        
        for col, label in [("ДР", "день рождения"), ("Годовщина", "годовщина")]:
            date_str = str(row[col]).strip()
            if date_str != 'nan':
                try:
                    day, month = map(int, date_str.split("."))
                    event_date = datetime(today.year, month, day).date()

                    if event_date < today:
                        event_date = datetime(today.year + 1, month, day).date()
                    
                    diff = (event_date - today).days

                    if 0 <= diff <= days_ahead:
                        reminders.append((event_date, name, label))
                except (ValueError, IndexError):
                    logger.warning(f"Неверный формат даты для {name} в колонке {col}: '{date_str}'")

    reminders.sort(key=lambda x: x[0])
    return reminders

# Функция для проверки событий на год вперед
def get_all_events_for_year():
    today = datetime.now(pytz.timezone("Europe/Moscow")).date()
    events = []

    for _, row in df.iterrows():
        name = row["Имя"]

        for col, label in [("ДР", "день рождения"), ("Годовщина", "годовщина")]:
            date_str = str(row[col]).strip()
            if date_str != 'nan':
                try:
                    day, month = map(int, date_str.split("."))
                    event_date = datetime(today.year, month, day).date()

                    if event_date < today:
                        event_date = datetime(today.year + 1, month, day).date()

                    events.append((event_date, name, label))
                except (ValueError, IndexError):
                    logger.warning(f"Неверный формат даты для {name} в колонке {col}: '{date_str}'")

    events.sort(key=lambda x: x[0])
    return events

# Задача для JobQueue (ежедневная проверка)
async def daily_check(context: ContextTypes.DEFAULT_TYPE):
    reminders = get_events_in_period(days_ahead=2)
    for event_date, name, label in reminders:
        diff = (event_date.date() - datetime.now(pytz.timezone("Europe/Moscow")).date()).days
        if diff == 0:
            msg = f"Сегодня у {name} {label}! 🎉 Не забудь написать поздравление!"
        else:
            msg = f"Через {diff} дн. у {name} {label}, не забудь поздравить!"
        await context.bot.send_message(chat_id=CHAT_ID, text=msg)

# Команда /help — показать все команды
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "Привет! Я буду напоминать про дни рождения и годовщины 🎉\n\n"
        "Вот список команд:\n"
        "/start - Начать работу с ботом\n"
        "/help - Показать список всех команд\n"
        "/today - Показать события на ближайшие 3 дня\n"
        "/week - Показать события на ближайшую неделю\n"
        "/month - Показать все события на ближайший месяц\n"
        "/year - Показать все события на год"
    )
    await update.message.reply_text(help_text)

# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я буду напоминать про дни рождения и годовщины 🎉")

# Команда /today — показать ближайшие события (на 3 дня вперед)
async def today(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reminders = get_events_in_period(days_ahead=3)
    if reminders:
        text = "🎈 Ближайшие события (на сегодня и 2 дня вперед):\n" + "\n".join(
            f"Через {(event_date.date() - datetime.now(pytz.timezone('Europe/Moscow')).date()).days} дн. у {name} {label} ({event_date.strftime('%d.%m')})." if (event_date.date() - datetime.now(pytz.timezone('Europe/Moscow')).date()).days > 0 else f"Сегодня у {name} {label}!"
            for event_date, name, label in reminders
        )
        await update.message.reply_text(text)
    else:
        await update.message.reply_text("В ближайшие дни событий нет 😊")

# Команда /week — показать события на неделю вперед
async def week(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reminders = get_events_in_period(days_ahead=7)
    if reminders:
        text = "🗓 События на ближайшую неделю:\n" + "\n".join(
            f"{event_date.strftime('%d.%m')}: {name} → {label}"
            for event_date, name, label in reminders
        )
        await update.message.reply_text(text)
    else:
        await update.message.reply_text("В ближайшую неделю событий нет 🎈")

# Команда /month — показать события на месяц вперед
async def month(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reminders = get_events_in_period(days_ahead=30)
    if reminders:
        text = "🗓 События на ближайший месяц:\n" + "\n".join(
            f"{event_date.strftime('%d.%m')}: {name} → {label}"
            for event_date, name, label in reminders
        )
        await update.message.reply_text(text)
    else:
        await update.message.reply_text("В ближайший месяц событий нет 🎈")

# Команда /year — показать все события на год
async def year(update: Update, context: ContextTypes.DEFAULT_TYPE):
    events = get_all_events_for_year()
    if events:
        text = "🗓 Хронология событий на год:\n" + "\n".join(
            f"{event_date.strftime('%d.%m')}: {name} → {label}"
            for event_date, name, label in events
        )
        await update.message.reply_text(text)
    else:
        await update.message.reply_text("Событий на год не найдено.")

def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("today", today))
    app.add_handler(CommandHandler("week", week))
    app.add_handler(CommandHandler("month", month))
    app.add_handler(CommandHandler("year", year))

    job_queue = app.job_queue
    job_queue.run_daily(
        daily_check,
        time=datetime.strptime("09:00", "%H:%M").time(),
        chat_id=CHAT_ID,
        name="daily_check"
    )

    app.run_polling()

if __name__ == "__main__":
    main()
