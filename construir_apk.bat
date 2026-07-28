@echo off
echo ============================================================
echo  Lombricero - Construccion del APK Android
echo ============================================================
echo.

REM 1. Compilar el frontend
echo [1/4] Compilando el frontend (modo APK, sin service worker)...
cd frontend
call npm run build:apk
if errorlevel 1 (
    echo ERROR: Fallo la compilacion del frontend.
    pause
    exit /b 1
)

REM 2. Sincronizar con Capacitor (copia dist/ al proyecto Android)
echo.
echo [2/4] Sincronizando con Android...
call npx cap sync android
if errorlevel 1 (
    echo ERROR: Fallo la sincronizacion con Capacitor.
    echo Asegurate de haber ejecutado: npx cap add android
    pause
    exit /b 1
)

REM 3. Abrir Android Studio para compilar el APK
echo.
echo [3/4] Abriendo Android Studio...
echo.
echo  En Android Studio:
echo    Build ^> Build Bundle^(s^) / APK^(s^) ^> Build APK^(s^)
echo    El APK quedara en: android\app\build\outputs\apk\debug\
echo.
call npx cap open android

echo.
echo [4/4] Listo. Espera a que Android Studio termine de construir.
echo El APK de debug se puede instalar directamente en cualquier Android.
echo Para compartirlo: envialo por WhatsApp o copia por USB.
echo.
pause
