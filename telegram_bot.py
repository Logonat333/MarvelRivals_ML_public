import apscheduler.util

# Патчим astimezone, чтобы он не ругался на zoneinfo или другие tzinfo
apscheduler.util.astimezone = lambda tz: tz

import os
import sys
import re
import shutil
import logging
import csv
from datetime import datetime, time
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)
from telegram.constants import ParseMode
import pytz

# --- Настройка путей ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))
PARSER_DIR = os.path.join(BASE_DIR, "ML_MR_v1", "parser")
ML_DIR = os.path.join(BASE_DIR, "ML_MR_v1", "ML")
sys.path.extend([PARSER_DIR, ML_DIR])

# --- Telegram token from environment ---
TOKEN = os.getenv("TELEGRAM_TOKEN", "").strip()

from scraper import RivalMetaScraper
from io_utils import save_to_excel
from utils.data_loader import load_all_sheets
import modules.classification as cls
import modules.regression as reg
import modules.anomaly as an
import modules.causal_analysis as ca
import modules.synergy_graph as sg
import modules.ban_analysis as ba
import modules.recommender as rec
import modules.counter_pick as cp
import modules.resource_gap as rg
import modules.explainable as expl
import modules.report as rpt

logging.basicConfig(level=logging.INFO)

# --- States for ConversationHandler ---
MENU, ANALYZE, FEEDBACK = range(3)


def parse_player(name: str) -> str:
    """Ищет игрока по нику и возвращает путь к Excel с данными."""
    scraper = RivalMetaScraper()
    url = scraper.find_player_url(name)
    m = re.search(r"/player/(\d+)", url)
    if not m:
        scraper.close()
        raise ValueError("Не удалось извлечь player_id")
    player_id = m.group(1)
    scraper.open(url)
    matches, players = scraper.scrape_matches()
    scraper.close()
    return save_to_excel(player_id, matches, players)


def run_ml_analysis(file_path: str) -> str:
    base_report_dir = os.path.join(BASE_DIR, "ML_MR_v1", "data", "ML_report")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_dir = os.path.join(base_report_dir, f"report_{timestamp}")
    os.makedirs(report_dir, exist_ok=True)

    dest_path = os.path.join(report_dir, f"ML_{os.path.basename(file_path)}")
    shutil.copy(file_path, dest_path)
    matches_df, players_df, history_df = load_all_sheets(dest_path)

    cls_res = cls.run(matches_df, history_df, report_dir)
    reg_res = reg.run(matches_df, players_df, history_df, report_dir)
    anomaly_count = an.run(matches_df, history_df, report_dir)
    causal_dict = ca.run(matches_df, players_df, history_df, report_dir)
    synergy_results = sg.run(matches_df, players_df, history_df, report_dir)
    std_bans_df, ban_eff_df, targ_bans_df = ba.run(
        matches_df, players_df, history_df, report_dir
    )
    rec_list = rec.run(matches_df, players_df, history_df, report_dir)
    counter_df = cp.run(matches_df, players_df, history_df, report_dir)
    resource_gap_df = rg.run(matches_df, players_df, history_df, report_dir)
    expl.run(matches_df, history_df, report_dir)

    rpt.generate_report(
        report_dir,
        cls_res,
        reg_res,
        anomaly_count,
        causal_dict,
        synergy_results,
        std_bans_df,
        ban_eff_df,
        targ_bans_df,
        rec_list,
        counter_df,
        resource_gap_df,
    )
    return report_dir


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "<b>Почему мы это делаем?</b>\n\n"
        "Мы верим, что за сухими цифрами скрываются ценные уроки и истории ваших побед и ошибок. "
        "Грамотный анализ матчей помогает любому игроку учиться на своих играх и становиться сильнее.\n\n"
        "<b>Наша цель</b>\n\n"
        "Дать каждому—от казуала до профи—инструменты для быстрого и удобного получения инсайтов из своих рейтинговых матчей, "
        "чтобы вы могли целенаправленно работать над ошибками, усилить свои сильные стороны и повысить винрейт.\n\n"
        "<b>Что вы получите?</b>\n\n"
        "• Выявление аномальных игр для фокусного разбора необычных случаев.\n"
        "• Синергию героев в любых сочетаниях (до шести человек).\n"
        "• Анализ банов: топ-10 банов и их влияние на ваш винрейт.\n"
        "• Рекомендации по героям: топ-10 персонажей под ваш стиль.\n"
        "• Контр-пики против ваших любимых героев.\n"
        "• Обзор дефицита ресурсов (урон, хил, полученный урон) с указанием отступлений от средних показателей.\n"
        "• SHAP-график влияния ключевых факторов на победу.\n"
        "• Анализ влияния игровой сессии и рекомендация оптимальных перерывов."
    )
    keyboard = [["Получить анализ"], ["Оставить отзыв/пожелание"], ["Помочь проекту"]]
    markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text(
        text,
        reply_markup=markup,
        parse_mode=ParseMode.HTML
    )
    return MENU


async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "Получить анализ":
        await update.message.reply_text(
            "Введите имя игрока:", reply_markup=ReplyKeyboardRemove()
        )
        return ANALYZE
    if text == "Оставить отзыв/пожелание":
        await update.message.reply_text(
            "Оставьте свой отзыв/пожелание ниже. Мы его 100% рассмотрим",
            reply_markup=ReplyKeyboardRemove(),
        )
        return FEEDBACK
    if text == "Помочь проекту":
        await update.message.reply_text("9139393094")
        keyboard = [
            ["Получить анализ"],
            ["Оставить отзыв/пожелание"],
            ["Помочь проекту"],
        ]
        markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
        await update.message.reply_text("Выберите действие:", reply_markup=markup)
        return MENU
    await update.message.reply_text("Пожалуйста, выберите действие из меню")
    return MENU


async def handle_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    await update.message.reply_text(
        "Анализ займёт 5-10 минут. Пожалуйста, подождите..."
    )
    try:
        excel_path = parse_player(name)
        report_dir = run_ml_analysis(excel_path)
        archive = shutil.make_archive(report_dir, "zip", report_dir)
        with open(archive, "rb") as f:
            await update.message.reply_document(f)
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")
    keyboard = [["Получить анализ"], ["Оставить отзыв/пожелание"], ["Помочь проекту"]]
    markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("Выберите действие:", reply_markup=markup)
    return MENU


async def handle_feedback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    feedback = update.message.text
    feedback_file = os.path.join(BASE_DIR, "feedback.csv")
    file_exists = os.path.isfile(feedback_file)
    with open(feedback_file, "a", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["timestamp", "user_id", "feedback"])
        writer.writerow(
            [datetime.now().isoformat(), update.effective_user.id, feedback]
        )
    await update.message.reply_text("Спасибо за отзыв!")
    keyboard = [["Получить анализ"], ["Оставить отзыв/пожелание"], ["Помочь проекту"]]
    markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)
    await update.message.reply_text("Выберите действие:", reply_markup=markup)
    return MENU


async def analyze_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Используйте: /analyze <ник>")
        return
    name = context.args[0]
    try:
        excel_path = parse_player(name)
        report_dir = run_ml_analysis(excel_path)
        archive = shutil.make_archive(report_dir, "zip", report_dir)
        with open(archive, "rb") as f:
            await update.message.reply_document(f)
    except Exception as e:
        await update.message.reply_text(f"Ошибка: {e}")


def main():
    if not TOKEN:
        print("TELEGRAM_TOKEN not set")
        return

    # Создаём и запускаем приложение
    app = ApplicationBuilder().token(TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MENU: [MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler)],
            ANALYZE: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_name)],
            FEEDBACK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, handle_feedback)
            ],
        },
        fallbacks=[CommandHandler("start", start)],
    )

    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("analyze", analyze_cmd))

    app.run_polling()


if __name__ == "__main__":
    main()
