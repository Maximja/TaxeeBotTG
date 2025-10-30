from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler

# Простые импорты
from config import Config
from database import Database
from keyboards import Keyboards

# Состояния для ConversationHandler
CAR_BRAND, CAR_NUMBER, PROBLEM_TYPE, PROBLEM_DESCRIPTION = range(4)

class UserHandlers:
    def __init__(self, db: Database):
        self.db = db

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Команда /start"""
        user = update.message.from_user
        welcome_text = f"""
👋 Привет, {user.first_name}!

Я бот для оперативной связи с таксопарком.
Здесь вы можете быстро сообщить о проблемах с автомобилем.

Выберите действие:
        """
        await update.message.reply_text(welcome_text, reply_markup=Keyboards.main_menu())

    async def show_my_problems(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Показать последние заявки пользователя"""
        user = update.message.from_user

        # Получаем все проблемы
        problems = self.db.get_problems()

        # Фильтруем заявки текущего пользователя
        user_problems = [p for p in problems if p[1] == user.id]

        if not user_problems:
            await update.message.reply_text(
                "📭 У вас пока нет заявок",
                reply_markup=Keyboards.main_menu()
            )
            return

        # Показываем последние 5 заявок
        recent_problems = user_problems[:5]

        message = "📋 Ваши последние заявки:\n\n"

        for problem in recent_problems:
            problem_id, _, _, car_brand, car_number, problem_type, description, status, created_at, _ = problem

            status_icon = "🔴" if status == 'актуально' else "✅"
            status_text = "АКТУАЛЬНА" if status == 'актуально' else "РЕШЕНА"

            message += f"""{status_icon} Заявка #{problem_id}
    🚗 {car_brand} {car_number}
    📋 {problem_type}
    📝 {description[:50]}...
    📅 {created_at}
    🔄 {status_text}
    ────────────────────
    """

        await update.message.reply_text(
            message,
            reply_markup=Keyboards.main_menu()
        )
    async def start_problem_report(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Начало диалога сообщения о проблеме"""
        await update.message.reply_text(
            "Выберите марку автомобиля:",
            reply_markup=Keyboards.car_brands()
        )
        return CAR_BRAND

    async def get_car_brand(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получаем марку автомобиля"""
        text = update.message.text

        # Обработка кнопок навигации
        if text == "◀️ Назад":
            await update.message.reply_text(
                "❌ Нечего возвращать назад. Начните заново:",
                reply_markup=Keyboards.main_menu()
            )
            return ConversationHandler.END
        elif text == "🏠 Главное меню":
            await update.message.reply_text(
                "Возвращаемся в главное меню:",
                reply_markup=Keyboards.main_menu()
            )
            return ConversationHandler.END

        car_brand = text
        if car_brand not in Config.CAR_BRANDS:
            await update.message.reply_text(
                "Пожалуйста, выберите марку из предложенных вариантов:",
                reply_markup=Keyboards.car_brands()
            )
            return CAR_BRAND

        context.user_data['car_brand'] = car_brand
        await update.message.reply_text(
            "📝 Введите госномер автомобиля:",
            reply_markup=Keyboards.back_and_main()
        )
        return CAR_NUMBER

    async def get_car_number(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получаем госномер автомобиля"""
        text = update.message.text

        # Обработка кнопок навигации
        if text == "◀️ Назад":
            await update.message.reply_text(
                "Выберите марку автомобиля:",
                reply_markup=Keyboards.car_brands()
            )
            return CAR_BRAND
        elif text == "🏠 Главное меню":
            await update.message.reply_text(
                "Возвращаемся в главное меню:",
                reply_markup=Keyboards.main_menu()
            )
            context.user_data.clear()
            return ConversationHandler.END

        car_number = text.upper()
        context.user_data['car_number'] = car_number

        await update.message.reply_text(
            "Выберите тип проблемы:",
            reply_markup=Keyboards.problem_types()
        )
        return PROBLEM_TYPE

    async def get_problem_type(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получаем тип проблемы"""
        text = update.message.text

        # Обработка кнопок навигации
        if text == "◀️ Назад":
            await update.message.reply_text(
                "📝 Введите госномер автомобиля:",
                reply_markup=Keyboards.back_and_main()
            )
            return CAR_NUMBER
        elif text == "🏠 Главное меню":
            await update.message.reply_text(
                "Возвращаемся в главное меню:",
                reply_markup=Keyboards.main_menu()
            )
            context.user_data.clear()
            return ConversationHandler.END

        problem_type = text
        if problem_type not in Config.PROBLEM_TYPES:
            await update.message.reply_text(
                "Пожалуйста, выберите тип из предложенных вариантов:",
                reply_markup=Keyboards.problem_types()
            )
            return PROBLEM_TYPE

        context.user_data['problem_type'] = problem_type

        if problem_type == "Другое":
            await update.message.reply_text(
                "📝 Опишите проблему подробно:",
                reply_markup=Keyboards.back_and_main()
            )
        else:
            await update.message.reply_text(
                f"💬 Уточните проблему с {problem_type.lower()}:",
                reply_markup=Keyboards.back_and_main()
            )
        return PROBLEM_DESCRIPTION

    async def get_problem_description(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Получаем описание проблемы и сохраняем заявку"""
        text = update.message.text

        # Обработка кнопок навигации
        if text == "◀️ Назад":
            await update.message.reply_text(
                "Выберите тип проблемы:",
                reply_markup=Keyboards.problem_types()
            )
            return PROBLEM_TYPE
        elif text == "🏠 Главное меню":
            await update.message.reply_text(
                "Возвращаемся в главное меню:",
                reply_markup=Keyboards.main_menu()
            )
            context.user_data.clear()
            return ConversationHandler.END

        description = text
        user = update.message.from_user

        # Сохраняем проблему в базу
        problem_id = self.db.add_problem(
            driver_id=user.id,
            driver_name=f"{user.first_name} {user.last_name or ''}",
            car_brand=context.user_data['car_brand'],
            car_number=context.user_data['car_number'],
            problem_type=context.user_data['problem_type'],
            description=description
        )

        # Уведомляем администратора
        await self.notify_admin(update, context, problem_id, description)

        await update.message.reply_text(
            "✅ Спасибо! Ваша заявка принята. Мы уже работаем над проблемой!",
            reply_markup=Keyboards.main_menu()
        )

        # Очищаем данные пользователя
        context.user_data.clear()
        return ConversationHandler.END

    async def notify_admin(self, update: Update, context: ContextTypes.DEFAULT_TYPE, problem_id: int, description: str):
        """Уведомляем администратора о новой проблеме"""
        user = update.message.from_user
        problem_info = f"""
🚨 НОВАЯ ЗАЯВКА #{problem_id}

👤 Водитель: {user.first_name} {user.last_name or ''} (ID: {user.id})
🚗 Автомобиль: {context.user_data['car_brand']} {context.user_data['car_number']}
📋 Тип проблемы: {context.user_data['problem_type']}
📝 Описание: {description}

Для изменения статуса используйте команду /admin
        """

        try:
            await context.bot.send_message(
                chat_id=Config.ADMIN_ID,
                text=problem_info
            )
        except Exception as e:
            print(f"Не удалось уведомить администратора: {e}")

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Отмена диалога"""
        await update.message.reply_text(
            "❌ Диалог отменен",
            reply_markup=Keyboards.main_menu()
        )
        context.user_data.clear()
        return ConversationHandler.END

    async def handle_user_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Обработка обычных сообщений от пользователей"""
        text = update.message.text

        # Обработка кнопки "Главное меню" из любого места
        if text == "🏠 Главное меню":
            await update.message.reply_text(
                "Возвращаемся в главное меню:",
                reply_markup=Keyboards.main_menu()
            )
            return

        # Обработка кнопки "Назад" вне диалога
        if text == "◀️ Назад":
            await update.message.reply_text(
                "Вы уже в главном меню",
                reply_markup=Keyboards.main_menu()
            )
            return