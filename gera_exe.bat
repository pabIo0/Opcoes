@echo off
echo ===========================================
echo   INICIANDO COMPILACAO: scraper_opcoes
echo ===========================================

:: O comando abaixo executa o PyInstaller
pyinstaller --onefile --console --clean --name "scraper_opcoes" scraper_opcoes.py

echo.
echo ===========================================
echo   ORGANIZANDO ARQUIVOS E LIMPANDO CACHE...
echo ===========================================

:: 1. Move o executavel da pasta dist para a pasta atual (representada pelo ponto .)
move /Y "dist\scraper_opcoes.exe" .

:: 2. Apaga as pastas de cache e o arquivo spec
rd /s /q build
rd /s /q dist
del /f /q "scraper_opcoes.spec"

echo.
echo ===========================================
echo   PROCESSO CONCLUIDO! O executavel esta na raiz.
echo ===========================================
pause