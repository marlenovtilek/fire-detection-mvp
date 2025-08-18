import os
import json
import hashlib
import paho.mqtt.client as mqtt

from django.core.management.base import BaseCommand
from mqtt_listener.models import DetectionEvent

# --- Функции обратного вызова MQTT ---
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Успешное подключение к MQTT брокеру!")
        # Подписываемся на топик AI-сервиса
        client.subscribe("frigate/events/detections")
        print("Подписались на топик 'frigate/events/detections'")
    else:
        print(f"Не удалось подключиться, код возврата: {rc}")

def generate_event_id(camera_name, detection):
    """
    Генерируем уникальный id для события на основе камеры и координат
    detection = [cls, conf, x1, y1, x2, y2]
    """
    key_str = f"{camera_name}_{detection[0]}_{detection[2]}_{detection[3]}_{detection[4]}_{detection[5]}"
    return hashlib.md5(key_str.encode("utf-8")).hexdigest()

def on_message(client, userdata, msg):
    print(f"\nПолучено сообщение из топика '{msg.topic}'")
    
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        camera_name = data.get("camera")
        detections = data.get("detections", [])

        for det in detections:
            cls, conf, x1, y1, x2, y2 = det
            event_id = generate_event_id(camera_name, det)

            if not DetectionEvent.objects.filter(event_id=event_id).exists():
                DetectionEvent.objects.create(
                    event_id=event_id,
                    camera_name=camera_name,
                    label=str(cls),  # или маппинг классов на текст
                    frame_time=None,  # если нужно, можно добавить timestamp
                    score=conf
                )
                print(f"СОБЫТИЕ СОХРАНЕНО В БД: {cls} с ID {event_id}")
            else:
                print(f"Событие с ID {event_id} уже существует. Пропускаем.")
    except Exception as e:
        print(f"Ошибка обработки сообщения: {e}")


# --- Команда Django ---
class Command(BaseCommand):
    help = 'Запускает MQTT-клиента для прослушивания результатов детекции'

    def handle(self, *args, **kwargs):
        # Читаем переменные окружения
        MQTT_USER = os.getenv('MQTT_USER')
        MQTT_PASSWORD = os.getenv('MQTT_PASSWORD')
        MQTT_HOST = os.getenv('MQTT_HOST', 'mqtt_service')  # Docker сервис
        MQTT_PORT = int(os.getenv('MQTT_PORT', 1883))
        
        client = mqtt.Client()
        
        if MQTT_USER and MQTT_PASSWORD:
            client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
            print(f"Используем аутентификацию для MQTT с пользователем: {MQTT_USER}")

        client.on_connect = on_connect
        client.on_message = on_message

        try:
            client.connect(MQTT_HOST, MQTT_PORT, 60)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Ошибка подключения к MQTT: {e}"))
            return

        self.stdout.write(self.style.SUCCESS('MQTT-слушатель запущен и готов сохранять события...'))
        client.loop_forever()
