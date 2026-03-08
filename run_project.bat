@echo off
setlocal

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python virtual environment...
  python -m venv .venv
)

call ".venv\Scripts\activate.bat"

echo Installing backend dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -r backend\requirements.txt

echo Installing frontend dependencies...
pushd frontend
npm install
popd

echo Starting backend server (http://localhost:5000)...
start "EcoCollect Backend" cmd /k ".venv\Scripts\python.exe app.py"

echo Starting frontend dev server (http://localhost:5173)...
start "EcoCollect Frontend" cmd /k "cd frontend && npm run dev -- --host 0.0.0.0 --port 5173"

echo.
echo EcoCollect started.
echo Backend:  http://localhost:5000
echo Frontend: http://localhost:5173
echo.
echo To run required tests from terminal:
echo   .venv\Scripts\python.exe scripts\run_required_tests.py

endlocal
