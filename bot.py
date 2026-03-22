import os
from dotenv import load_dotenv
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from data import restaurant_data
from storage import add_booking, get_available_tables

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")


def main_menu():
    return ReplyKeyboardMarkup(
        [["Bron qilish", "Mening bronim"], ["Yordam", "Qayta boshlash"]],
        resize_keyboard=True
    )


def get_keyboard(items, extra_buttons=None):
    keyboard = [[item] for item in items]
    if extra_buttons:
        keyboard.extend(extra_buttons)
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def calculate_total(order):
    total = 0

    if order.get("table_type"):
        total += restaurant_data["tables"][order["table_type"]]["price"]

    if order.get("food"):
        total += restaurant_data["foods"][order["food"]]

    if order.get("drink"):
        total += restaurant_data["drinks"][order["drink"]]

    if order.get("salad"):
        total += restaurant_data["salads"][order["salad"]]

    if order.get("dessert"):
        total += restaurant_data["desserts"][order["dessert"]]

    return total


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text(
        "Assalomu alaykum!\nRestaurant Booking Botga xush kelibsiz.",
        reply_markup=main_menu()
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = str(update.effective_user.id)

    if text in ["/start", "Qayta boshlash"]:
        await start(update, context)
        return

    if text == "Yordam":
        await update.message.reply_text(
            "Bu bot orqali oldindan stol va taom buyurtma qilishingiz mumkin.",
            reply_markup=main_menu()
        )
        return

    if text == "Bron qilish":
        context.user_data.clear()
        context.user_data["step"] = "date"
        await update.message.reply_text(
            "Sanani tanlang:",
            reply_markup=get_keyboard(
                restaurant_data["dates"],
                [["Bosh menyu"]]
            )
        )
        return

    if text == "Bosh menyu":
        await update.message.reply_text("Bosh menyuga qaytdingiz.", reply_markup=main_menu())
        return

    if text == "Mening bronim":
        booking = context.user_data.get("last_booking")
        if not booking:
            await update.message.reply_text(
                "Sizda hali bron yo'q.",
                reply_markup=main_menu()
            )
            return

        message = (
            f"📅 Sana: {booking['date']}\n"
            f"🕒 Vaqt: {booking['time']}\n"
            f"🪑 Stol: {booking['table_type']}\n"
            f"🍽 Taom: {booking['food']}\n"
            f"🥤 Ichimlik: {booking['drink']}\n"
            f"🥗 Salat: {booking['salad']}\n"
            f"🍰 Shirinlik: {booking['dessert']}\n"
            f"💰 Jami: {booking['total']} so'm\n"
            f"✅ Holat: Tasdiqlangan"
        )
        await update.message.reply_text(message, reply_markup=main_menu())
        return

    step = context.user_data.get("step")

    if step == "date":
        if text not in restaurant_data["dates"]:
            await update.message.reply_text("Iltimos, berilgan sanadan tanlang.")
            return

        context.user_data["date"] = text
        context.user_data["step"] = "time"

        await update.message.reply_text(
            "Vaqtni tanlang:",
            reply_markup=get_keyboard(
                restaurant_data["times"],
                [["Bosh menyu"]]
            )
        )
        return

    if step == "time":
        if text not in restaurant_data["times"]:
            await update.message.reply_text("Iltimos, berilgan vaqtlardan tanlang.")
            return

        context.user_data["time"] = text
        context.user_data["step"] = "table"

        available_tables = get_available_tables(
            context.user_data["date"],
            context.user_data["time"]
        )

        table_buttons = []
        for table_name, info in available_tables.items():
            if info["available"] > 0:
                table_buttons.append(
                    f"{table_name} ({info['available']} ta bo'sh)"
                )

        if not table_buttons:
            await update.message.reply_text(
                "Bu sana va vaqt uchun barcha joylar band.",
                reply_markup=main_menu()
            )
            context.user_data.clear()
            return

        await update.message.reply_text(
            "Stol turini tanlang:",
            reply_markup=get_keyboard(table_buttons, [["Bosh menyu"]])
        )
        return

    if step == "table":
        selected_table = None
        for table_name in restaurant_data["tables"].keys():
            if text.startswith(table_name):
                selected_table = table_name
                break

        if not selected_table:
            await update.message.reply_text("Iltimos, mavjud stol turidan tanlang.")
            return

        context.user_data["table_type"] = selected_table
        context.user_data["step"] = "food"

        await update.message.reply_text(
            "Taomni tanlang:",
            reply_markup=get_keyboard(
                list(restaurant_data["foods"].keys()),
                [["Bosh menyu"]]
            )
        )
        return

    if step == "food":
        if text not in restaurant_data["foods"]:
            await update.message.reply_text("Iltimos, menyudagi taomlardan tanlang.")
            return

        context.user_data["food"] = text
        context.user_data["step"] = "drink"

        await update.message.reply_text(
            "Ichimlikni tanlang:",
            reply_markup=get_keyboard(
                list(restaurant_data["drinks"].keys()),
                [["Bosh menyu"]]
            )
        )
        return

    if step == "drink":
        if text not in restaurant_data["drinks"]:
            await update.message.reply_text("Iltimos, menyudagi ichimliklardan tanlang.")
            return

        context.user_data["drink"] = text
        context.user_data["step"] = "salad"

        await update.message.reply_text(
            "Salatni tanlang:",
            reply_markup=get_keyboard(
                list(restaurant_data["salads"].keys()),
                [["Bosh menyu"]]
            )
        )
        return

    if step == "salad":
        if text not in restaurant_data["salads"]:
            await update.message.reply_text("Iltimos, menyudagi salatlardan tanlang.")
            return

        context.user_data["salad"] = text
        context.user_data["step"] = "dessert"

        await update.message.reply_text(
            "Shirinlikni tanlang:",
            reply_markup=get_keyboard(
                list(restaurant_data["desserts"].keys()),
                [["Bosh menyu"]]
            )
        )
        return

    if step == "dessert":
        if text not in restaurant_data["desserts"]:
            await update.message.reply_text("Iltimos, menyudagi shirinliklardan tanlang.")
            return

        context.user_data["dessert"] = text
        context.user_data["step"] = "confirm"

        total = calculate_total(context.user_data)
        context.user_data["total"] = total

        summary = (
            f"📅 Sana: {context.user_data['date']}\n"
            f"🕒 Vaqt: {context.user_data['time']}\n"
            f"🪑 Stol: {context.user_data['table_type']}\n"
            f"🍽 Taom: {context.user_data['food']}\n"
            f"🥤 Ichimlik: {context.user_data['drink']}\n"
            f"🥗 Salat: {context.user_data['salad']}\n"
            f"🍰 Shirinlik: {context.user_data['dessert']}\n"
            f"💰 Jami balans: {total} so'm\n\n"
            f"Buyurtmani tasdiqlaysizmi?"
        )

        await update.message.reply_text(
            summary,
            reply_markup=ReplyKeyboardMarkup(
                [["To'lov qilish", "Bekor qilish"], ["Bosh menyu"]],
                resize_keyboard=True
            )
        )
        return

    if step == "confirm":
        if text == "Bekor qilish":
            context.user_data.clear()
            await update.message.reply_text(
                "Buyurtma bekor qilindi.",
                reply_markup=main_menu()
            )
            return

        if text == "To'lov qilish":
            booking = {
                "user_id": user_id,
                "date": context.user_data["date"],
                "time": context.user_data["time"],
                "table_type": context.user_data["table_type"],
                "food": context.user_data["food"],
                "drink": context.user_data["drink"],
                "salad": context.user_data["salad"],
                "dessert": context.user_data["dessert"],
                "total": context.user_data["total"]
            }

            add_booking(booking)
            context.user_data["last_booking"] = booking
            context.user_data.clear()
            context.user_data["last_booking"] = booking

            await update.message.reply_text(
                "✅ To'lov muvaffaqiyatli qabul qilindi.\nBron tasdiqlandi.",
                reply_markup=main_menu()
            )
            return

        await update.message.reply_text("Iltimos, tugmalardan foydalaning.")
        return

    await update.message.reply_text(
        "Iltimos, menyudan foydalaning.",
        reply_markup=main_menu()
    )


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Restaurant bot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()