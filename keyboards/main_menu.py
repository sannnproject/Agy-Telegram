from telegram import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu():
    keyboard = [
        [
            InlineKeyboardButton(
                "New Agent",
                callback_data="new_agent"
            ),
            InlineKeyboardButton(
                "Agent Status",
                callback_data="agent_status"
            )
        ],
        [
            InlineKeyboardButton(
                "Stop Agent",
                callback_data="stop_agent"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)
