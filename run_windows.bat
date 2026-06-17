@echo off
set SILVERORDER_ENV=development
py -m pip install -r requirements.txt
py app.py
pause
