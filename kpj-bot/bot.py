from telegram import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

# ---------------------- TOKEN BOT ----------------------
TOKEN = "8599300415:AAGdel09lcZUqGQ-8C_LlMxMAA-_fQH12bo"

# mode:
# - choose_jumlah
# - input_kpj
# None → wajib /start

# ---------------------- VALIDASI ----------------------
def is_valid_kpj(kpj: str) -> bool:
    kpj = kpj.strip().upper()
    return len(kpj) == 11 and kpj[9].isdigit() and kpj[10].isdigit()

# ---------------------- MESIN HITUNG SUPER CEPAT + FIX B1 ----------------------
def generate_kpj_series(kpj: str, jumlah: int):
    kpj = kpj.strip().upper()

    first9 = kpj[:9]      # 9 digit pertama
    first8 = kpj[:8]      # 8 digit pertama
    base9 = int(kpj[8])   # digit ke-9
    d10 = int(kpj[9])     # digit ke-10
    d11 = int(kpj[10])    # digit ke-11

    # -------- HITUNG B1 (BENAR) --------
    x = d11 + 2 * d10 + (1 if d10 > 4 else 0)
    if x >= 20:
        x -= 20
    elif x >= 10:
        x -= 10

    # B1 = 9 digit pertama + "0" + x
    b1 = first9 + "0" + str(x)
    results = [b1]

    # B1 punya digit10 = 0, digit11 = x
    prev10 = 0
    prev11 = x

    # -------- DERET BERIKUTNYA --------
    for i in range(2, jumlah + 1):
        block = (i - 1) // 10
        ninth = (base9 + block) % 10

        next10 = (prev10 + 1) % 10

        step = 3 if prev10 == 4 else 2
        next11 = (prev11 - step) % 10

        results.append(first8 + str(ninth) + str(next10) + str(next11))
        prev10, prev11 = next10, next11

    return [r.upper() for r in results]

# ---------------------- /start ----------------------
async def start(update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["mode"] = "choose_jumlah"

    keyboard = [
        ["🔟 10", "Ⓜ️ 20"],
        ["📦 50", "💯 100"]
    ]

    await update.message.reply_text(
        "Pilih jumlah hasil deret KPJ:",
        reply_markup=ReplyKeyboardMarkup(
            keyboard,
            one_time_keyboard=True,
            resize_keyboard=True
        )
    )

# ---------------------- TEXT HANDLER ----------------------
async def text_handler(update, context: ContextTypes.DEFAULT_TYPE):
    mode = context.user_data.get("mode")
    text = update.message.text.strip()

    if mode is None:
        await update.message.reply_text("Silakan kirim /start dulu.")
        return

    # ---------------- PILIH JUMLAH ----------------
    if mode == "choose_jumlah":
        angka = "".join(ch for ch in text if ch.isdigit())
        if angka not in ("10", "20", "50", "100"):
            await update.message.reply_text("Pilih 10 / 20 / 50 / 100.")
            return

        context.user_data["jumlah"] = int(angka)
        context.user_data["mode"] = "input_kpj"

        await update.message.reply_text(
            "Jumlah dipilih.\n\nSekarang kirimkan KPJ (11 karakter)."
        )
        return

    # ---------------- INPUT KPJ ----------------
    if mode == "input_kpj":
        kpj = text.upper()

        if not is_valid_kpj(kpj):
            await update.message.reply_text(
                "KPJ harus 11 karakter & digit ke-10/11 wajib angka.\n"
                "Contoh: 96K20298523"
            )
            return

        jumlah = context.user_data.get("jumlah", 10)
        hasil = generate_kpj_series(kpj, jumlah)

        context.user_data["kpj"] = kpj
        context.user_data["hasil"] = hasil

        list_text = "\n".join(f"`{h}`" for h in hasil)

        output = (
            "🔥 *DERET KPJ SUPER CEPAT* 🔥\n"
            f"📌 *Input:* `{kpj}`\n"
            f"📊 *Jumlah:* `{jumlah}`\n"
            "━━━━━━━━━━━━━━━━━━━━\n" +
            list_text +
            "\n━━━━━━━━━━━━━━━━━━━━"
        )

        keyboard = [
            [InlineKeyboardButton("🔄 Generate Ulang", callback_data="regen")],
            [InlineKeyboardButton("📋 Copy Semua", callback_data="copy_all")],
            [InlineKeyboardButton("📋 Copy Per Baris", callback_data="copy_each")],
            [InlineKeyboardButton("🆕 Input KPJ Baru", callback_data="new_kpj")],
            [InlineKeyboardButton("🏠 Kembali ke Menu", callback_data="menu")]
        ]

        await update.message.reply_markdown(
            output,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

# ---------------------- CALLBACK BUTTON ----------------------
async def button_handler(update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    await query.answer()

    hasil = context.user_data.get("hasil", [])
    kpj = context.user_data.get("kpj", "")
    jumlah = context.user_data.get("jumlah", 10)

    # -------- REGEN --------
    if data == "regen":
        if not kpj:
            await query.message.reply_text("Belum ada KPJ.")
            return
        hasil = generate_kpj_series(kpj, jumlah)
        context.user_data["hasil"] = hasil
        txt = "🔄 *Generate Ulang Selesai!* 🔄\n\n" + "\n".join(f"`{h}`" for h in hasil)
        await query.message.reply_markdown(txt)
        return

    # -------- COPY SEMUA --------
    if data == "copy_all":
        if not hasil:
            await query.message.reply_text("Tidak ada hasil.")
            return
        isi = "\n".join(hasil)
        await query.message.reply_text(f"📋 Copy Semua:\n```\n{isi}\n```", parse_mode="Markdown")
        return

    # -------- COPY PER BARIS --------
    if data == "copy_each":
        if not hasil:
            await query.message.reply_text("Tidak ada hasil.")
            return
        keyboard = [[InlineKeyboardButton(h, callback_data=f"cp_{h}")] for h in hasil]
        await query.message.reply_text(
            "Pilih baris yang mau dicopy:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if data.startswith("cp_"):
        item = data[3:]
        await query.message.reply_text(f"📋 Copy:\n`{item}`", parse_mode="Markdown")
        return

    # -------- KPJ BARU --------
    if data == "new_kpj":
        context.user_data["mode"] = "input_kpj"
        await query.message.reply_text("🆕 Masukkan KPJ baru:")
        return

    # -------- KEMBALI KE MENU --------
    if data == "menu":
        context.user_data["mode"] = "choose_jumlah"

        keyboard = [
            ["🔟 10", "Ⓜ️ 20"],
            ["📦 50", "💯 100"]
        ]

        await query.message.reply_text(
            "Pilih jumlah hasil deret KPJ:",
            reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True)
        )
        return

# ---------------------- MAIN ----------------------
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("BOT SUPER CEPAT KPJ BERJALAN...")
    app.run_polling()

if __name__ == "__main__":
    main()
