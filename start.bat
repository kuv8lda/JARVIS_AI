@echo off
echo Starting JARVIS_HYBRID...

echo Starting RabbitMQ...
start "RabbitMQ" rabbitmq-server

timeout /t 5

echo Starting Python API...
start "API" cmd /k "cd JARVIS_PY && python api.py"

timeout /t 3

echo Starting Telegram Bot...
start "Telegram" cmd /k "cd JARVIS_PY && python main.py"

timeout /t 3

echo Starting Discord Bridge...
start "Discord" cmd /k "cd JARVIS_JS && npm start"

echo All services started!
pause