from telegram import Update
from telegram.ext import ContextTypes

# Простые импорты
from config import Config
from keyboards import Keyboards
from status_manager import StatusManager

class CallbackHandlers:
    def __init__(self, db, status_manager: StatusManager):
        self.db = db
        self.status_manager = status_manager

    async def handle_inline_buttons(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка нажатий на инлайн кнопки"""
        query = update.callback_query
        await query.answer()

        user_id = query.from_user.id
        data = query.data

        print(f"Received callback: {data} from user: {user_id}")  # Debug

        # Обработка навигационных кнопок (доступны всем)
        if data == "main_menu":
            await query.message.edit_text(
                "Возвращаемся в главное меню...",
                reply_markup=None
            )
            await query.message.reply_text(
                "Главное меню:",
                reply_markup=Keyboards.main_menu()
            )
            return

        if data == "back_to_list":
            stats = self.db.get_stats()
            welcome_text = f"""
⚙️ Панель администратора

📊 Статистика:
• Всего заявок: {stats[0]}
• Актуальные: {stats[1]}
• Решено: {stats[2]}

Выберите действие:
            """
            await query.message.edit_text(
                welcome_text,
                reply_markup=Keyboards.admin_menu()
            )
            return

        # Проверка прав администратора для остальных действий
        if user_id != Config.ADMIN_ID:
            await query.message.reply_text("⛔ У вас нет доступа")
            return

        # Обработка кнопок просмотра списков
        if data == "show_active":
            problems = self.status_manager.get_problems_by_status('актуально')
            if problems:
                # Сохраняем в контекст для навигации
                context.user_data['current_problems'] = problems
                context.user_data['current_title'] = "🔴 АКТУАЛЬНЫЕ ПРОБЛЕМЫ"
                await self.send_problem_detail(update, problems[0], "🔴 АКТУАЛЬНЫЕ ПРОБЛЕМЫ", 0, len(problems))
            else:
                await query.message.edit_text("📭 Нет актуальных заявок")
            return
        elif data == "show_resolved":
            problems = self.status_manager.get_problems_by_status('решено')
            if problems:
                # Сохраняем в контекст для навигации
                context.user_data['current_problems'] = problems
                context.user_data['current_title'] = "✅ РЕШЕННЫЕ ПРОБЛЕМЫ"
                await self.send_problem_detail(update, problems[0], "✅ РЕШЕННЫЕ ПРОБЛЕМЫ", 0, len(problems))
            else:
                await query.message.edit_text("📭 Нет решенных заявок")
            return
        elif data == "show_all":
            problems = self.status_manager.get_all_problems()
            if problems:
                # Сохраняем в контекст для навигации
                context.user_data['current_problems'] = problems
                context.user_data['current_title'] = "📋 ВСЕ ПРОБЛЕМЫ"
                await self.send_problem_detail(update, problems[0], "📋 ВСЕ ПРОБЛЕМЫ", 0, len(problems))
            else:
                await query.message.edit_text("📭 Нет заявок")
            return

        # Обработка навигации между заявками
        if data.startswith('nav_'):
            nav_index = int(data.split('_')[1])
            # Получаем текущий список проблем из контекста
            current_problems = context.user_data.get('current_problems', [])
            current_title = context.user_data.get('current_title', '📋 ЗАЯВКИ')

            if 0 <= nav_index < len(current_problems):
                problem = current_problems[nav_index]
                await self.send_problem_detail(update, problem, current_title, nav_index, len(current_problems))
            return

        # Обработка кнопок управления конкретной заявкой
        if any(data.startswith(prefix) for prefix in
               ['resolve_', 'active_', 'details_', 'delete_', 'confirm_delete_', 'cancel_delete_']):
            problem_id = int(data.split('_')[1])

            if data.startswith('resolve_'):
                if self.status_manager.resolve_problem(problem_id):
                    # Обновляем сообщение с заявкой
                    problem = self.status_manager.get_problem_by_id(problem_id)
                    current_problems = context.user_data.get('current_problems', [])
                    current_index = next((i for i, p in enumerate(current_problems) if p[0] == problem_id), 0)
                    current_title = context.user_data.get('current_title', '📋 ЗАЯВКИ')
                    if problem:
                        await self.send_problem_detail(update, problem, current_title, current_index,
                                                       len(current_problems))

            elif data.startswith('active_'):
                if self.status_manager.activate_problem(problem_id):
                    # Обновляем сообщение с заявкой
                    problem = self.status_manager.get_problem_by_id(problem_id)
                    current_problems = context.user_data.get('current_problems', [])
                    current_index = next((i for i, p in enumerate(current_problems) if p[0] == problem_id), 0)
                    current_title = context.user_data.get('current_title', '📋 ЗАЯВКИ')
                    if problem:
                        await self.send_problem_detail(update, problem, current_title, current_index,
                                                       len(current_problems))

            elif data.startswith('details_'):
                await query.answer("ℹ️ Вы уже просматриваете эту заявку")

            elif data.startswith('delete_'):
                await query.message.reply_text(
                    f"⚠️ Вы уверены что хотите удалить заявку #{problem_id}?",
                    reply_markup=Keyboards.confirm_delete(problem_id)
                )

            elif data.startswith('confirm_delete_'):
                # TODO: Реализовать удаление из базы данных
                await query.message.reply_text(f"🗑️ Заявка #{problem_id} удалена")
                await query.message.delete()

            elif data.startswith('cancel_delete_'):
                await query.answer("❌ Удаление отменено")

    async def send_problem_detail(self, update: Update, problem: tuple, title: str, current_index: int, total: int):
        """Отправляет детальную информацию о заявке с кнопками управления"""
        message = self.status_manager.format_problem_message(problem)
        problem_id = problem[0]

        # Добавляем информацию о номере заявки в списке
        navigation_info = f"\n\n📋 Заявка {current_index + 1} из {total}"
        full_message = message + navigation_info

        query = update.callback_query
        await query.edit_message_text(
            full_message,
            reply_markup=Keyboards.admin_problem_actions(problem_id, current_index, total)
        )