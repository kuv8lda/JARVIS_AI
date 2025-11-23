@echo off
echo Starting JARVIS_HYBRID with Channel Service...

echo Starting RabbitMQ...
start "RabbitMQ" rabbitmq-server

timeout /t 5

echo Starting Redis...
start "Redis" redis-server

timeout /t 3

echo Starting Channel Service...
start "Channel Service" cmd /k "cd channel-service && python main.py"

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
echo.
echo Services running:
echo - RabbitMQ: http://localhost:15672
echo - Redis: localhost:6379
echo - Channel Service: http://localhost:8001
echo - Main API: http://localhost:5000
echo - Telegram Bot: Active
echo - Discord Bridge: Active
echo.
echo Channel Service API: http://localhost:8001/docs
echo Health Check: http://localhost:8001/api/v1/health
pause