@echo off
title SpeakPro - IELTS Speaking Platform Start
color 0a

echo ===================================================
echo   SpeakPro - IELTS Speaking Platform ishga tushmoqda
echo ===================================================
echo.

:: Hozirgi papkaga o'tish
cd /d "%~dp0"

:: 1. Virtual muhitni tekshirish va faollashtirish
if not exist venv (
    echo [XATO] "venv" papkasi topilmadi!
    echo Iltimos, virtual muhit yaratilganligiga ishonch hosil qiling.
    pause
    exit /b
)

echo [1/4] Virtual muhit faollashtirilmoqda...
call venv\Scripts\activate
if %errorlevel% neq 0 (
    echo [XATO] Virtual muhitni faollashtirib bo'lmadi.
    pause
    exit /b
)

:: 2. Kutubxonalarni tekshirish / yangilash
echo [2/4] Zaruriy kutubxonalar tekshirilmoqda...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [OGOHLANTIRISH] Ayrim kutubxonalarni o'rnatishda xatolik yuz berdi.
)

:: 3. Bazani migratsiya qilish
echo [3/4] Ma'lumotlar bazasi yangilanmoqda...
python manage.py migrate
if %errorlevel% neq 0 (
    echo [OGOHLANTIRISH] Bazani migratsiya qilishda xatolik. Bazangiz to'g'ri sozlanganligini tekshiring.
)

:: 4. Brauzerni ochish va serverni ishga tushirish
echo [4/4] Brauzer ochilmoqda va server ishga tushirilmoqda...
start http://127.0.0.1:8000/
python manage.py runserver

pause
