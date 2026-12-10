@echo off
REM Build the web version of Cognitive Adventure (also used for Android testing / APK)
cd /d "%~dp0"
.venv\Scripts\python.exe tools\make_backgrounds.py
.venv\Scripts\python.exe -m pygbag --build --title "Cognitive Adventure" --template web_template.tmpl --icon cognitive_adventure/favicon.png cognitive_adventure
echo.
echo Web build ready in cognitive_adventure\build\web
echo Run:  .venv\Scripts\python.exe serve_web.py
