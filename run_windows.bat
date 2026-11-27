@echo off
setlocal
echo ============================================
echo  SPELLBOUND: Rise of the Arcane
echo ============================================
if not exist .venv (
    python -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python generate_cards.py
python main.py
pause
