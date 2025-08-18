from django.db import models

# Create your models here.

class DetectionEvent(models.Model):
    # Уникальный ID события, который присылает Frigate
    event_id = models.CharField(max_length=255, primary_key=True, help_text="Уникальный ID события от Frigate")
    
    # Название камеры
    camera_name = models.CharField(max_length=100, help_text="Название камеры")
    
    # Что было обнаружено (person, fire, etc.)
    label = models.CharField(max_length=100, help_text="Тип обнаруженного объекта")
    
    # Время, когда событие произошло (в формате Unix timestamp)
    frame_time = models.FloatField(help_text="Время события в формате Unix timestamp")
    
    # Уверенность модели в процентах
    score = models.FloatField(help_text="Уверенность модели (от 0.0 до 1.0)")
    
    # Время, когда мы сохранили это событие в нашу базу
    created_at = models.DateTimeField(auto_now_add=True, help_text="Время сохранения записи в БД")

    def __str__(self):
        # Это для красивого отображения в админке
        return f"{self.label} на камере '{self.camera_name}' в {self.event_id}"

    class Meta:
        # Сортируем события по убыванию времени, чтобы новые были сверху
        ordering = ['-frame_time']