import paho.mqtt.client as mqtt
import time
import os
import json
import cv2
import numpy as np
import base64  # Важный импорт для декодирования снимка
from ultralytics import YOLO

# --- НАСТРОЙКИ ---
# Получаем из .env файла
MQTT_HOST = os.getenv("MQTT_HOST", "mqtt_service")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
MQTT_USER = os.getenv("MQTT_USER")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD")
MODEL_PATH = os.getenv("MODEL_PATH", "/models/best.pt")
CONFIDENCE_THRESHOLD = 0.2  # Порог уверенности для детекции

print("--- AI Detector Service (Event Listener v2) ---")
print(f"Загрузка модели из: {MODEL_PATH}")

# Проверка существования файла модели
if not os.path.exists(MODEL_PATH):
    print(f"КРИТИЧЕСКАЯ ОШИБКА: Файл модели не найден по пути {MODEL_PATH}")
    print("Проверьте volume mapping в docker-compose.yml и переменную окружения MODEL_PATH.")
    exit()

model = YOLO(MODEL_PATH)
print("Модель успешно загружена.")
print(f"Классы модели: {model.names}")


def on_connect(client, userdata, flags, rc, properties=None):
    """Вызывается при подключении к MQTT брокеру."""
    if rc == 0:
        print("Успешное подключение к MQTT Брокеру (API v2)!")
        # --- ИЗМЕНЕНИЕ: Подписываемся на главный топик событий Frigate ---
        client.subscribe("frigate/events")
    else:
        print(f"Не удалось подключиться, код возврата: {rc}")


def on_message(client, userdata, msg):
    """Вызывается при получении нового сообщения от Frigate."""
    try:
        # Декодируем JSON-сообщение о событии
        event_data = json.loads(msg.payload.decode())

        # Нас интересует только НАЧАЛО нового события ('new')
        if event_data['type'] == 'new':
            event_id = event_data['after']['id']
            label = event_data['after']['label']
            print(f"Получено новое событие: '{label}' с ID {event_id}")

            # --- ИЗМЕНЕНИЕ: Проверяем, есть ли в сообщении закодированный снимок ---
            if 'snapshot' in event_data['after'] and event_data['after']['snapshot']:
                print("Снимок найден в сообщении. Декодирую...")
                
                # Извлекаем строку base64 и декодируем ее в байты
                image_b64 = event_data['after']['snapshot']
                image_bytes = base64.b64decode(image_b64)
                
                # Конвертируем байты в изображение OpenCV
                nparr = np.frombuffer(image_bytes, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

                if img is None:
                    print("Не удалось декодировать изображение из base64.")
                    return

                # --- Анализ изображения (эта часть остается прежней) ---
                print("Начинаю анализ изображения...")
                results = model(img)

                found_objects = False
                for result in results:
                    for box in result.boxes:
                        confidence = float(box.conf.item())
                        if confidence > CONFIDENCE_THRESHOLD:
                            found_objects = True
                            class_id = int(box.cls.item())
                            class_name = model.names[class_id]
                            
                            # Реагируем только на огонь, если он есть в модели
                            if 'fire' in class_name.lower():
                                print(f"!!! ОБНАРУЖЕН ОГОНЬ !!! Класс: {class_name} с уверенностью {confidence:.2f}")
                                
                                # Публикуем результат в наш собственный топик
                                payload = {"type": "detection", "camera": "my_webcam", "label": "fire", "confidence": confidence}
                                client.publish("detections/fire_alert", json.dumps(payload), qos=1)

                if not found_objects:
                    print("На данном кадре подходящие объекты (огонь) не найдены.")
            else:
                print("Событие пришло без снимка.")

    except json.JSONDecodeError:
        print("Ошибка: получено некорректное JSON-сообщение.")
    except Exception as e:
        print(f"Произошла непредвиденная ошибка при обработке сообщения: {e}")


# --- Настройка и запуск MQTT клиента (эта часть остается прежней) ---
client = mqtt.Client()
if MQTT_USER and MQTT_PASSWORD:
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
client.on_connect = on_connect
client.on_message = on_message

# Цикл повторных попыток подключения
connected = False
while not connected:
    try:
        print("Попытка подключения к MQTT брокеру...")
        client.connect(MQTT_HOST, MQTT_PORT, 60)
        connected = True
    except Exception as e:
        print(f"Подключение не удалось: {e}. Повторная попытка через 5 секунд...")
        time.sleep(5)

# Запускаем основной цикл прослушивания
client.loop_forever()