from telegram import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from config import Config


class Keyboards:
    @staticmethod
    def main_menu():
        return ReplyKeyboardMarkup([
            ["📝 Сообщить о проблеме"],
            ["ℹ️ Мои последние заявки"]
        ], resize_keyboard=True)

    @staticmethod
    def car_brands():
        buttons = [[brand] for brand in Config.CAR_BRANDS]
        buttons.append(["◀️ Назад", "🏠 Главное меню"])
        return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

    @staticmethod
    def problem_types():
        buttons = [Config.PROBLEM_TYPES[i:i + 2] for i in range(0, len(Config.PROBLEM_TYPES), 2)]
        buttons.append(["◀️ Назад", "🏠 Главное меню"])
        return ReplyKeyboardMarkup(buttons, resize_keyboard=True)

    @staticmethod
    def cancel():
        return ReplyKeyboardMarkup([["❌ Отмена"]], resize_keyboard=True)

    @staticmethod
    def back_and_main():
        return ReplyKeyboardMarkup([["◀️ Назад", "🏠 Главное меню"]], resize_keyboard=True)

    @staticmethod
    def admin_menu():
        return ReplyKeyboardMarkup([
            ["📊 Статистика", "📋 Актуальные проблемы"],
            ["✅ Решенные проблемы", "📝 Все проблемы"],
            ["🔄 Управление заявками", "🏠 Главное меню"]
        ], resize_keyboard=True)

    @staticmethod
    def admin_problem_actions(problem_id, current_index, total_problems):
        buttons = [
            [
                InlineKeyboardButton("✅ Решено", callback_data=f"resolve_{problem_id}"),
                InlineKeyboardButton("🔴 Актуально", callback_data=f"active_{problem_id}")
            ],
            [
                InlineKeyboardButton("📋 Подробнее", callback_data=f"details_{problem_id}"),
                InlineKeyboardButton("🗑️ Удалить", callback_data=f"delete_{problem_id}")
            ]
        ]

        nav_buttons = []
        row = []
        for i in range(total_problems):
            emoji = "🔴" if i == current_index else "⚪"
            btn_text = f"{emoji}{i + 1}"
            row.append(InlineKeyboardButton(btn_text, callback_data=f"nav_{i}"))

            if len(row) == 5 or i == total_problems - 1:
                nav_buttons.append(row)
                row = []

        if nav_buttons:
            buttons.extend(nav_buttons)

        buttons.append([
            InlineKeyboardButton("◀️ Назад к списку", callback_data="back_to_list"),
            InlineKeyboardButton("🏠 Главное меню", callback_data="main_menu")
        ])

        return InlineKeyboardMarkup(buttons)

    @staticmethod
    def admin_back_to_list():
        return ReplyKeyboardMarkup([["◀️ Назад к списку"]], resize_keyboard=True)

    @staticmethod
    def confirm_delete(problem_id):
        return InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Да, удалить", callback_data=f"confirm_delete_{problem_id}"),
                InlineKeyboardButton("❌ Отмена", callback_data=f"cancel_delete_{problem_id}")
            ]
        ])