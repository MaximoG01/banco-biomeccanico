@echo off
rem Studio Moco: avvia il server locale (solo questo PC, http://127.0.0.1:8770) e apre la pagina nel browser.
rem Chiudere questa finestra spegne lo Studio (un Moco in corso si ferma: usare prima "Ferma a fine fase").
title Studio Moco
cd /d "%~dp0.."
"C:\Users\Massimo.Giacon\miniforge3\envs\opensim\python.exe" moco\studio_server.py
pause
