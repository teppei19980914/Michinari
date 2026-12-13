@echo off
rem Run the pre-release smoke test (see scripts/release_smoke.py).
rem
rem release.bat already runs these checks as part of the release gate, so the
rem normal release flow does NOT need this file. Use it when you want to run the
rem smoke on its own (for example while investigating a migration problem).
rem
rem It checks the two things the test suites cannot cover:
rem   1. the app actually starts and answers (schema upgrade + seeding included)
rem   2. the existing user database can be migrated without losing rows
rem
rem Add --package to also extract the latest dist zip and start the real
rem Michinari.exe. That is off by default because the packaged app bundles the
rem frontend and therefore opens a browser window on startup.
rem
rem Both run against throwaway copies: the app starts on a free port with a
rem temporary database, and the migration is applied to a copy of data/michinari.db.
rem Nothing touches a running app or the real data.
rem
rem See build.bat for why "uv sync" is retried (OneDrive file locking) and why
rem every check below uses the single-line "if COND goto label" form, and for
rem why we wait on / hold the git-automation lock below (SessionStart hook
rem checkout race, 2026-12-12, OPERATIONS.md 7.4).
cd /d "%~dp0"

rem NOTE: do not name this variable GIT_DIR -- git treats that name as a
rem git-dir override, so every git subprocess launched later in this process
rem (uv run -> python -> pytest -> the git commands pytest's fixtures spawn
rem in throwaway temp repos) would point at this repo's .git instead of
rem discovering its own, and fail with exit 128. (2026-12-13)
set REPO_GIT_DIR=%~dp0..\.git
set CHECKOUT_LOCK=%REPO_GIT_DIR%\git-automation-checkout.lock
set BUILD_LOCK=%REPO_GIT_DIR%\build-in-progress.lock
set CHECKOUT_WAIT=0

:checkout_wait
if not exist "%CHECKOUT_LOCK%" goto checkout_clear
set /a CHECKOUT_WAIT+=1
if %CHECKOUT_WAIT% GEQ 20 goto checkout_clear
echo.
echo [git-automation] A session start branch switch seems to be in progress.
echo Waiting briefly (%CHECKOUT_WAIT%/20)...
rem "ping" instead of "timeout /nobreak": see build.bat.
ping -n 2 127.0.0.1 >nul
goto checkout_wait

:checkout_clear
for /f %%T in ('powershell -NoProfile -Command "[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()"') do set BUILD_LOCK_TS=%%T
>"%BUILD_LOCK%" echo %BUILD_LOCK_TS%

set SYNC_ATTEMPTS=0

:sync_retry
set /a SYNC_ATTEMPTS+=1
uv sync
if not errorlevel 1 goto sync_done

if %SYNC_ATTEMPTS% GEQ 5 goto sync_failed

echo.
echo uv sync failed (attempt %SYNC_ATTEMPTS%/5). Usual causes: OneDrive
echo briefly locking files under .venv, or a temporary network/DNS failure
echo reaching pypi.org. Retrying in 3 seconds...
timeout /t 3 /nobreak >nul
goto sync_retry

:sync_failed
echo.
echo uv sync failed %SYNC_ATTEMPTS% times in a row. Aborting.
echo If the log above shows "os error 396" (hardlink to a cloud file),
echo run "uv cache clean" once and try again. See OPERATIONS.md 7.4.
echo If it shows "dns error" / "os error 11001", pypi.org could not be
echo reached: check the network connection and run smoke.bat again.
echo.
del /f /q "%BUILD_LOCK%" >nul 2>&1
pause
exit /b 1

:sync_done
uv run --no-sync python scripts\release_smoke.py
if %errorlevel% neq 0 (
    echo.
    echo Smoke test failed. Fix the problems above.
) else (
    echo.
    echo Smoke test passed.
)
del /f /q "%BUILD_LOCK%" >nul 2>&1
pause
