@echo off
call "%~dp0..\VERIFY-WINDOWS.cmd" %*
exit /b %errorlevel%
