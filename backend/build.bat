@echo off
rem Build, package, and zip the distribution (see scripts/build_package.py).
rem You will be prompted to enter the release version while this runs.
rem Uploading the zip to GitHub Releases is a manual step (scripts/publish_release.py).
cd /d "%~dp0"

rem "uv sync" (run implicitly by "uv run") occasionally fails to remove files
rem under .venv with an access-denied error while this repo lives inside a
rem OneDrive-synced folder (OneDrive briefly locks files during background
rem sync). Retry just the sync step a few times before giving up; the actual
rem test/build below only runs once the environment is confirmed in sync.
rem NOTE: a different OneDrive-related failure ("os error 396", hardlinking a
rem cloud file) is NOT fixed by retrying; it is avoided up front by
rem link-mode = "copy" in pyproject.toml ([tool.uv]). See OPERATIONS.md 7.4.
rem NOTE: every check below uses the single-line "if COND goto label" form.
rem "goto" inside a parenthesized if-block can corrupt cmd.exe's parser and
rem make the whole script abort silently, so no goto ever appears inside ( ).

rem A Claude Code session's SessionStart hook can run "git checkout" on this
rem same shared working tree (daily branch automation). That checkout rewrites
rem files, and if it races with this script reading them, you get a transient
rem "file not found" (not an OneDrive lock) -- this actually happened on
rem 2026-12-12 with the newtonx_adk path dependency. The hook and this script
rem share a lock file under .git/ to avoid that; wait briefly for it to clear,
rem then hold our own lock for the rest of this script so the hook waits too.
rem See OPERATIONS.md 7.4.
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
rem "ping" instead of "timeout /nobreak": timeout.exe refuses to run at all
rem ("Input redirection is not supported") when stdin is not a real console,
rem which breaks this wait if build.bat is ever launched non-interactively.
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
echo reached: check the network connection and run build.bat again.
echo.
del /f /q "%BUILD_LOCK%" >nul 2>&1
pause
exit /b 1

:sync_done
uv run --no-sync python scripts\build_package.py
if %errorlevel% neq 0 (
    echo.
    echo Build failed. See the log above for details.
) else (
    echo.
    echo Build completed successfully.
)
del /f /q "%BUILD_LOCK%" >nul 2>&1
pause
