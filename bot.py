import os
from pytube import YouTube
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters, CallbackQueryHandler

# توكن البوت من متغير البيئة
TOKEN = os.environ.get("BOT_TOKEN")

# حفظ روابط المستخدمين مؤقتاً
links = {}

# رسالة البداية
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أهلاً! أرسل رابط يوتيوب 🎬 وسأعطيك خيارات التحميل:"
    )

# استقبال رابط اليوتيوب
async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    
    if "youtu" not in url:
        return await update.message.reply_text("رجاءً أرسل رابط يوتيوب صالح!")

    links[update.effective_user.id] = url
    yt = YouTube(url)
    title = yt.title.replace("/", "_")

    # أزرار الجودة وMP3
    keyboard = [
        [InlineKeyboardButton("MP3 🎵", callback_data="mp3")],
        [
            InlineKeyboardButton("360p 📽", callback_data="360p"),
            InlineKeyboardButton("720p 🎬", callback_data="720p")
        ],
        [InlineKeyboardButton("1080p HD 📺", callback_data="1080p")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(f"اختر الجودة أو MP3 للفيديو:\n\n{title}", reply_markup=reply_markup)

# التعامل مع الأزرار
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id

    if user_id not in links:
        return await query.edit_message_text("الرابط غير موجود، أرسل رابط أولاً.")

    url = links[user_id]
    yt = YouTube(url)

    await query.edit_message_text("جارِ التحميل… ⏳")

    try:
        if query.data == "mp3":
            stream = yt.streams.filter(only_audio=True).first()
            filename = stream.download()
            mp3_name = filename.replace(".mp4", ".mp3")
            os.rename(filename, mp3_name)
            await query.message.reply_document(open(mp3_name, "rb"))
            os.remove(mp3_name)
        else:
            resolution = query.data
            stream = yt.streams.filter(progressive=True, file_extension="mp4", res=resolution).first()
            if not stream:
                stream = yt.streams.filter(progressive=True, file_extension="mp4").order_by("resolution").desc().first()
            filename = stream.download()
            await query.message.reply_document(open(filename, "rb"))
            os.remove(filename)
    except Exception as e:
        await query.message.reply_text(f"حدث خطأ أثناء التنزيل: {e}")

# إنشاء وتشغيل البوت
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_video))
app.add_handler(CallbackQueryHandler(button))
app.run_polling()