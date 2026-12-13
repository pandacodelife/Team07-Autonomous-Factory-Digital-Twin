@echo off
call "%~dp0..\RUN-TESTS.cmd" %*
exit /b %errorlevel%
