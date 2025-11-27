#!/bin/bash

echo "======================================"
echo "🔥 AUTO DEPLOY BOT KPJ KE GITHUB & RAILWAY 🔥"
echo "======================================"

# Step 1: Add semua perubahan
git add .

# Step 2: Commit otomatis
git commit -m "update bot otomatis" 2>/dev/null

# Step 3: Push ke GitHub
echo "🚀 Push ke GitHub..."
git push origin main

echo "======================================"
echo "🔥 BOT SUDAH DIPUSH, MENUNGGU RAILWAY REDEPLOY 🔥"
echo "======================================"
echo "Biasanya Railway auto rebuild dalam 5–10 detik."
echo "Cek status di:"
echo "👉 https://railway.app/project"
