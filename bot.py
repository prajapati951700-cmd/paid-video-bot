import os
from flask import Flask, request
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from dotenv import load_dotenv

# Load environment variables
load_dotenv()
BOT_TOKEN = os.getenv("Bot_TOKEN")
ADMIN_ID = os.getenv("ADMIN_ID")
UPI_ID = os.getenv("UPI_ID")
# Video list: name -> (price, file path)
VIDEOS = {
    "python": (50, "videos/python.mp4"),
    "hacking": (100, "videos/hacking.mp4"),
    "datascience": (150, "videos/datascience.mp4")
}

# Flask app
app_flask = Flask(__name__)

# Telegram application
application = Application.builder().token(BOT_TOKEN).build()

# /start command
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "Available videos for purchase:\n\n"
    for name, (price, _) in VIDEOS.items():
        text += f"• {name} — ₹{price} (/buy_{name})\n"
    await update.message.reply_text(text)

# Buy video command
async def buy_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    video_key = update.message.text.replace("/buy_", "")
    if video_key in VIDEOS:
        price, _ = VIDEOS[video_key]
        context.user_data["pending_video"] = video_key
        await update.message.reply_text(
            f"To purchase '{video_key}' video:\n"
            f"Pay ₹{price} to UPI ID: {UPI_ID}\n"
            f"Then send payment proof (screenshot) here."
        )

# Admin approves purchase
async def approve(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if str(update.effective_user.id) != ADMIN_ID:
        return
    if len(context.args) != 2:
        await update.message.reply_text("Usage: /approve <user_id> <video_name>")
        return

    user_id, video_name = context.args
    if video_name in VIDEOS:
        _, file_path = VIDEOS[video_name]
        try:
            await context.bot.send_document(
                chat_id=int(user_id),
                document=open(file_path, "rb")
            )
            await update.message.reply_text("Video sent successfully.")
        except FileNotFoundError:
            await update.message.reply_text("Video file not found.")

# Handle payment proof from user
async def handle_proof(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(
        f"Payment proof received.\n"
        f"Please wait for admin approval.\n"
        f"Admin ID: {ADMIN_ID}"
    )

# Add handlers
application.add_handler(CommandHandler("start", start))
for name in VIDEOS.keys():
    application.add_handler(CommandHandler(f"buy_{name}", buy_video))
application.add_handler(CommandHandler("approve", approve))
application.add_handler(MessageHandler(filters.PHOTO | filters.TEXT, handle_proof))

# Flask route for webhook
@app_flask.route(f"/{BOT_TOKEN}", methods=["POST"])
def webhook():
    update = Update.de_json(request.get_json(force=True), application.bot)
    application.update_queue.put(update)
    return "ok"

# Main entry
if __name__ == "__main__":
    app_flask.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
