@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ============================================================
echo   Plati AI - Pornire completa pentru demo locala
echo ============================================================
echo.

if not exist ".env" (
    echo [!] Nu exista fisierul .env - il copiez din .env.example
    copy ".env.example" ".env" >nul
    echo [!] ATENTIE: completeaza GEMINI_API_KEY in .env inainte de a continua!
    pause
)

echo [1/4] Verific PostgreSQL...
sc query postgresql-x64-16 2>nul | find "RUNNING" >nul
if errorlevel 1 (
    echo       Pornesc serviciul PostgreSQL...
    net start postgresql-x64-16 >nul 2>&1
    if errorlevel 1 (
        echo       [!] Nu am putut porni PostgreSQL automat ^(poate necesita drepturi de admin^).
        echo       [!] Porneste-l manual din services.msc daca backend-ul nu se conecteaza.
    ) else (
        echo       PostgreSQL pornit.
    )
) else (
    echo       PostgreSQL ruleaza deja.
)
echo.

echo [2/4] Pornesc backend-ul FastAPI pe http://localhost:8000 ...
start "Plati AI - Backend (FastAPI)" cmd /k "set "PYTHONUTF8=1" && call venv\Scripts\activate.bat && uvicorn main:app --reload --port 8000"

echo [3/4] Pornesc interfata React pe http://localhost:5173 ...
start "Plati AI - GUI (React)" cmd /k "set "PATH=C:\Program Files\nodejs;%PATH%" && cd /d GUI\shadcn-admin-main && npm run dev -- --host 127.0.0.1"

echo [4/4] Astept pornirea serverelor (Whisper se incarca la primul start, ~15-20s)...
timeout /t 15 /nobreak >nul
start "" "http://localhost:5173"
start "" "http://localhost:8000/docs"

echo.
echo ============================================================
echo   Gata!
echo   Backend (Swagger / API):  http://localhost:8000/docs
echo   GUI (interfata React):    http://localhost:5173
echo   Smart Cashflow Calendar:  http://localhost:5173/cashflow-calendar
echo.
echo   Endpoint-uri API v1 (fricțiune zero, testabile direct din /docs):
echo     POST /api/v1/extract-invoice  -^> PDF/poza factura -^> extrage + QR plata
echo     POST /api/v1/voice-task       -^> mesaj vocal (.ogg/.mp4/.m4a) -^> task
echo     POST /api/v1/vision-task      -^> screenshot (SMS/notificare) -^> task
echo     POST /api/v1/chat             -^> intrebare -^> raspuns AI Copilot
echo     GET  /api/v1/calendar/analytics -^> calendar fiscal + prag TVA + dividende
echo.
echo   Pentru indexare manuala multi-tenant (utilitare demo mai vechi):
echo     GET  /tenants                          -^> afla tenant_id-ul de test
echo     POST /tenants/{tenant_id}/invoices/upload  (poza inclusa: tests\factura-demo.png)
echo     POST /tenants/{tenant_id}/invoices/manual
echo.
echo   Inchide ferestrele "Backend" si "GUI" pentru a opri serviciile.
echo ============================================================
pause
