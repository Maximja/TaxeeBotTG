import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler, CallbackQueryHandler

# Простые импорты
from config import Config
from database import Database
from keyboards import Keyboards
from status_manager import StatusManager
from user_handlers import UserHandlers
from admin_handlers import AdminHandlers
from callback_handlers import CallbackHandlers
# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaxiBot:
    def __init__(self):
        self.db = Database()
        self.status_manager = StatusManager(self.db)
        self.user_handlers = UserHandlers(self.db)
        self.admin_handlers = AdminHandlers(self.db, self.status_manager)
        self.callback_handlers = CallbackHandlers(self.db, self.status_manager)

        self.application = Application.builder().token(Config.BOT_TOKEN).build()
        self.setup_handlers()

    def setup_handlers(self):
        """Настраиваем обработчики команд"""
        # Команды для водителей
        self.application.add_handler(CallbackQueryHandler(
            self.callback_handlers.handle_inline_buttons,
            pattern="^(resolve|active|details|delete|confirm_delete|cancel_delete|back_to_list|main_menu|show_active|show_resolved|show_all|nav)"
        ))
        # Обработчик диалога сообщения о проблеме
        conv_handler = ConversationHandler(
            entry_points=[
                MessageHandler(filters.Regex("📝 Сообщить о проблеме"), self.user_handlers.start_problem_report)],
            states={
                0: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.user_handlers.get_car_brand)],
                1: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.user_handlers.get_car_number)],
                2: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.user_handlers.get_problem_type)],
                3: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.user_handlers.get_problem_description)],
            },
            fallbacks=[MessageHandler(filters.Regex("❌ Отмена"), self.user_handlers.cancel)]
        )
        self.application.add_handler(conv_handler)

        # Команды для администратора
        self.application.add_handler(CommandHandler("admin", self.admin_handlers.admin_panel))
        self.application.add_handler(MessageHandler(filters.Regex("📊 Статистика"), self.admin_handlers.show_stats))
        self.application.add_handler(
            MessageHandler(filters.Regex("📋 Актуальные проблемы"), self.admin_handlers.show_active_problems))
        self.application.add_handler(
            MessageHandler(filters.Regex("✅ Решенные проблемы"), self.admin_handlers.show_resolved_problems))
        self.application.add_handler(
            MessageHandler(filters.Regex("📝 Все проблемы"), self.admin_handlers.show_all_problems))
        self.application.add_handler(
            MessageHandler(filters.Regex("🔄 Управление заявками"), self.admin_handlers.manage_problems))
        self.application.add_handler(
            MessageHandler(filters.Regex("◀️ Назад к списку"), self.admin_handlers.admin_panel))
        self.application.add_handler(
            MessageHandler(filters.Regex("ℹ️ Мои последние заявки"), self.user_handlers.show_my_problems))
        # Обработка инлайн кнопок
        self.application.add_handler(CallbackQueryHandler(
            self.callback_handlers.handle_inline_buttons,
            pattern="^(resolve|active|details|delete|confirm_delete|cancel_delete|back_to_list|main_menu|show_active|show_resolved|show_all|nav)_"
        ))

        # Обработка текстовых сообщений
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Роутинг сообщений между пользователями и админами"""
        user_id = update.message.from_user.id

        if user_id == Config.ADMIN_ID:
            # Сообщения от админа
            await self.admin_handlers.handle_admin_message(update, context)
        else:
            # Сообщения от обычных пользователей
            await self.user_handlers.handle_user_message(update, context)

    def run(self):
        """Запуск бота"""
        print("🤖 Бот запущен...")
        self.application.run_polling()


if __name__ == "__main__":
    bot = TaxiBot()
    bot.run()