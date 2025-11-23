@echo off
echo Installing AI dependencies for channel analysis...

cd JARVIS_PY
pip install pyrogram tgcrypto transformers torch --index-url https://download.pytorch.org/whl/cpu

echo.
echo Channel analysis ready!
echo.
echo New commands available:
echo /add_channel @channel_name
echo /my_channels  
echo /summary
echo /channels_help
echo.
pause