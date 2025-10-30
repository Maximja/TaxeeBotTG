from telegram import Update
from telegram.ext import ContextTypes

# Простые импорты
from config import Config
from keyboards import Keyboards
from status_manager import StatusManager

class AdminHandlers:
    def __init__(self, db, status_manager: StatusManager):
        self.db = db
        self.status_manager = status_manager

    async def admin_panel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Панель администратора"""
        user_id = update.message.from_user.id

        if user_id != Config.ADMIN_ID:
            await update.message.reply_text("⛔ У вас нет доступа к этой команде")
            return

        stats = self.db.get_stats()
        welcome_text = f"""
⚙️ Панель администратора

📊 Статистика:
• Всего заявок: {stats[0]}
• Актуальные: {stats[1]}
• Решено: {stats[2]}

Выберите действие:
        """
        await update.message.reply_text(welcome_text, reply_markup=Keyboards.admin_menu())

    async def show_stats(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать статистику"""
        if update.message.from_user.id != Config.ADMIN_ID:
            return

        stats_text = self.status_manager.get_stats_message()
        await update.message.reply_text(stats_text)

    async def show_active_problems(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать актуальные проблемы"""
        if update.message.from_user.id != Config.ADMIN_ID:
            return

        problems = self.status_manager.get_problems_by_status('актуально')
        await self.send_problems_list(update, context, problems, "🔴 АКТУАЛЬНЫЕ ПРОБЛЕМЫ")

    async def show_resolved_problems(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать решенные проблемы"""
        if update.message.from_user.id != Config.ADMIN_ID:
            return

        problems = self.status_manager.get_problems_by_status('решено')
        await self.send_problems_list(update, context, problems, "✅ РЕШЕННЫЕ ПРОБЛЕМЫ")

    async def show_all_problems(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать все проблемы"""
        if update.message.from_user.id != Config.ADMIN_ID:
            return

        problems = self.status_manager.get_all_problems()
        await self.send_problems_list(update,context, problems, "📋 ВСЕ ПРОБЛЕМЫ")

    async def send_problems_list(self, update: Update, context: ContextTypes.DEFAULT_TYPE, problems: list, title: str):
        """Отправляет список проблем с кнопками управления"""
        if not problems:
            await update.message.reply_text(f"📭 {title}\n\nНет заявок")
            return

        # Сохраняем текущий список проблем в контексте
        context.user_data['current_problems'] = problems
        context.user_data['current_title'] = title

        # Отправляем первую заявку с кнопками управления
        first_problem = problems[0]
        await self.send_problem_detail(update, first_problem, title, 0, len(problems))
    async def send_problem_detail(self, update: Update, problem: tuple, title: str, current_index: int, total: int):
        """Отправляет детальную информацию о заявке с кнопками управления"""
        message = self.status_manager.format_problem_message(problem)
        problem_id = problem[0]

        # Добавляем информацию о номере заявки в списке
        navigation_info = f"\n\n📋 Заявка {current_index + 1} из {total}"
        full_message = message + navigation_info

        await update.message.reply_text(
            full_message,
            reply_markup=Keyboards.admin_problem_actions(problem_id, current_index, total)
        )

    async def manage_problems(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Управление заявками - поиск по номеру"""
        if update.message.from_user.id != Config.ADMIN_ID:
            return

        await update.message.reply_text(
            "🔍 **Управление заявками**\n\n"
            "Введите номер заявки для управления (например: 1)\n"
            "Или выберите действие из меню:",
            reply_markup=Keyboards.admin_back_to_list()
        )

    async def handle_admin_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка админских команд - ручной ввод номеров заявок"""
        if update.message.from_user.id != Config.ADMIN_ID:
            return

        text = update.message.text

        # Попытка распознать номер заявки
        if text.isdigit():
            problem_id = int(text)
            problem = self.status_manager.get_problem_by_id(problem_id)

            if problem:
                # Сохраняем в контекст для навигации
                context.user_data['current_problems'] = [problem]
                context.user_data['current_title'] = "НАЙДЕННАЯ ЗАЯВКА"
                await self.send_problem_detail(update, problem, "НАЙДЕННАЯ ЗАЯВКА", 0, 1)
            else:
                await update.message.reply_text(f"❌ Заявка #{problem_id} не найдена")
            return

        text_lower = text.lower()
        if text_lower.startswith('решить ') or text_lower.startswith('закрыть '):
            try:
                problem_id = int(text_lower.split()[1])
                if self.status_manager.resolve_problem(problem_id):
                    await update.message.reply_text(f"✅ Заявка #{problem_id} отмечена как решенная")
                else:
                    await update.message.reply_text(f"❌ Ошибка при обновлении заявки #{problem_id}")
            except (ValueError, IndexError):
                await update.message.reply_text("❌ Используйте: 'решить НОМЕР' или 'закрыть НОМЕР'")
        elif text_lower.startswith('открыть '):
            try:
                problem_id = int(text_lower.split()[1])
                if self.status_manager.activate_problem(problem_id):
                    await update.message.reply_text(f"🔴 Заявка #{problem_id} отмечена как актуальная")
                else:
                    await update.message.reply_text(f"❌ Ошибка при обновлении заявки #{problem_id}")
            except (ValueError, IndexError):
                await update.message.reply_text("❌ Используйте: 'открыть НОМЕР'")