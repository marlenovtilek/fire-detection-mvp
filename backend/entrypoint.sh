#!/bin/sh

# Ждем, пока база данных будет готова (хорошая практика)
echo "Waiting for db..."
# В нашем случае с sqlite3 это не так критично, но для postgres/mysql обязательно
# python manage.py flush --no-input # Очистка БД при каждом старте (для теста)
poetry run python manage.py migrate

# Запускаем MQTT-слушателя В ФОНОВОМ РЕЖИМЕ
echo "Starting MQTT listener..."
poetry run python manage.py listen_mqtt &

# Запускаем веб-сервер НА ПЕРЕДНЕМ ПЛАНЕ
# Это важно, чтобы контейнер не завершился сразу после запуска
echo "Starting Django runserver..."
poetry run python manage.py runserver 0.0.0.0:8000