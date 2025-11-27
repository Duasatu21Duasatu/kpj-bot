from telegram import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

# ---------------------- KONFIGURASI BOT ----------------------
TOKEN = "8599300415:AAGdel09lcZUqGQ-8C_LlMxMAA-_fQH12bo"

# mode:
# - "choose_jumlah" : user lagi milih jumlah (10/20/50/100)
# - "input_kpj"     : user lagi input KPJ
# kalau None       : suruh /start dulu

# ---------------------- VALIDASI ----------------------
def is_valid_kpj(kpj: str) -> bool:
    kpj = kpj.strip().upper()
    return len(kpj) == 11 and kpj[9].isdigit() and kpj[10].isdigit()

# ---------------------- MESIN HITUNG SUPER CEPAT ----------------------
def generate_kpj_series(kpj: str, jumlah: int):
    kpj = kpj.strip().upper()
    first8 = kpj[:8]
    base9 = int(kpj[8])
    d10 = int(kpj[9])
    d11 = int(kpj[10])

    # hitung B1
    x = d11 + 2 * d10 + (1 if d10 > 4 else 0)
    if x >= 20:
        x -= 20
    elif x >= 10:
        x -= 10

    results = [first8 + "0" + str(x)]

    prev10 = 0
    prev11 = x

    # deret berikutnya
    for i in range(2, jumlah + 1):
        block = (i - 1) // 10
        ninth = (base9 + block) % 10

        next10 = (prev10 + 1) % 10

        step = 3 if prev10 == 4 else 2
        next11 = (prev11 - step) % 10

        results.append(first8 + str(ninth) + str(next10) + str(next11))

        prev10 = next10
        prev11 = next11

    return [r.upper() for r in results]

# ---------------------- /start ----------------------
async def start(update, context: ContextTypes.DEFAULT_TYPE):
    # set mode pilih jumlah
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

# ---------------------- handler teks utama ----------------------
async def text_handler(update, context: ContextTypes.DEFAULT_TYPE):
    mode = context.user_data.get("mode")
    text = update.message.text.strip()

    # kalau belum /start
    if mode is None:
        await update.message.reply_text("Silakan kirim /start dulu untuk mulai.")
        return

    # -------- MODE PILIH JUMLAH --------
    if mode == "choose_jumlah":
        jumlah_str = "".join(ch for ch in text if ch.isdigit())

        if jumlah_str not in ("10", "20", "50", "100"):
            await update.message.reply_text("Pilih salah satu tombol 10 / 20 / 50 / 100.")
            return

        jumlah = int(jumlah_str)
        context.user_data["jumlah"] = jumlah
        context.user_data["mode"] = "input_kpj"

        await update.message.reply_text(
            f"Jumlah {jumlah} dipilih.\n\nSekarang kirimkan KPJ (11 karakter, contoh: 96K20298523)."
        )
        return

    # -------- MODE INPUT KPJ --------
    if mode == "input_kpj":
        kpj = text.upper()

        if not is_valid_kpj(kpj):
            await update.message.reply_text(
                "KPJ harus 11 karakter dan digit ke-10 & ke-11 wajib angka.\n"
                "Contoh valid: 96K20298523"
            )
            return

        jumlah = context.user_data.get("jumlah", 10)
        hasil = generate_kpj_series(kpj, jumlah)

        # simpan ke user_data utk tombol copy / regen
        context.user_data["kpj"] = kpj
        context.user_data["hasil"] = hasil

        list_text = "\n".join(f"`{h}`" for h in hasil)

        text_out = (
            "🔥 *DERET KPJ SUPER CEPAT* 🔥\n"
            f"📌 *Input:* `{kpj}`\n"
            f"📊 *Jumlah:* `{jumlah}`\n"
            "━━━━━━━━━━━━━━━━━━━━\n" +
            list_text +
            "\n━━━━━━━━━━━━━━━━━━━━\n"
            "Pilih tombol di bawah ini 👇"
        )

        keyboard = [
            [InlineKeyboardButton("🔄 Generate Ulang", callback_data="regen")],
            [InlineKeyboardButton("📋 Copy Semua", callback_data="copy_all")],
            [InlineKeyboardButton("📋 Copy Per Baris", callback_data="copy_each")],
            [InlineKeyboardButton("🆕 Input KPJ Baru", callback_data="new_kpj")],
            [InlineKeyboardButton("🏠 Kembali ke Menu", callback_data="menu")]
        ]

        await update.message.reply_markdown(
            text_out,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

# ---------------------- CALLBACK BUTTON ----------------------
async def button_handler(update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data = query.data
    await query.answer()

    hasil = context.user_data.get("hasil", [])
    kpj = context.user_data.get("kpj", "")
    jumlah = context.user_data.get("jumlah", 10)

    # -------- GENERATE ULANG --------
    if data == "regen":
        if not kpj:
            await query.message.reply_text("Belum ada KPJ. Kirim /start lalu input KPJ dulu.")
            return
        hasil = generate_kpj_series(kpj, jumlah)
        context.user_data["hasil"] = hasil

        txt = "🔄 *Generate Ulang Selesai!* 🔄\n\n" + "\n".join(f"`{h}`" for h in hasil)
        await query.message.reply_markdown(txt)
        return

    # -------- COPY SEMUA --------
    if data == "copy_all":
        if not hasil:
            await query.message.reply_text("Belum ada hasil. Kirim /start dulu.")
            return
        text_block = "\n".join(hasil)
        await query.message.reply_text(f"📋 Copy Semua:\n```\n{text_block}\n```", parse_mode="Markdown")
        return

    # -------- COPY PER BARIS (LIST TOMBOL) --------
    if data == "copy_each":
        if not hasil:
            await query.message.reply_text("Belum ada hasil. Kirim /start dulu.")
            return

        keyboard = [
            [InlineKeyboardButton(h, callback_data=f"cp_{h}")]
            for h in hasil
        ]
        await query.message.reply_text(
            "Pilih baris yang mau dicopy:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    # -------- COPY BARIS TUNGGAL --------
    if data.startswith("cp_"):
        item = data[3:]
        await query.message.reply_text(f"📋 Copy:\n`{item}`", parse_mode="Markdown")
        return

    # -------- INPUT KPJ BARU --------
    if data == "new_kpj":
        context.user_data["mode"] = "input_kpj"
        await query.message.reply_text("🆕 Masukkan KPJ baru (11 karakter):")
        return

    # -------- KEMBALI KE MENU (PILIH JUMLAH) --------
    if data == "menu":
        context.user_data["mode"] = "choose_jumlah"

        keyboard = [
            ["🔟 10", "Ⓜ️ 20"],
            ["📦 50", "💯 100"]
        ]

        await query.message.reply_text(
            "Kembali ke menu.\n\nPilih jumlah hasil deret KPJ:",
            reply_markup=ReplyKeyboardMarkup(
                keyboard,
                one_time_keyboard=True,
                resize_keyboard=True
            )
        )
        return

# ---------------------- /cancel ----------------------
async def cancel(update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Sesi dibatalkan. Ketik /start untuk mulai lagi.")

# ---------------------- MAIN ----------------------
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("BOT SUPER CEPAT KPJ berjalan...")
    app.run_polling()

if __name__ == "__main__":
    main()
