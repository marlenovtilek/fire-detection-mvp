from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import DetectionEvent
import datetime

@admin.register(DetectionEvent)
class DetectionEventAdmin(ModelAdmin):
    # Какие поля показывать в списке событий
    list_display = ('event_id', 'camera_name', 'label', 'get_event_time', 'score')
    
    # По каким полям можно фильтровать
    list_filter = ('label', 'camera_name')
    
    # По каким полям можно искать
    search_fields = ('event_id', 'label')
    
    # Поля только для чтения (чтобы их нельзя было случайно изменить)
    readonly_fields = ('event_id', 'camera_name', 'label', 'frame_time', 'score', 'created_at')

    # Кастомная функция, чтобы красиво отображать время
    def get_event_time(self, obj):
        return datetime.datetime.fromtimestamp(obj.frame_time).strftime('%Y-%m-%d %H:%M:%S')
    
    get_event_time.short_description = 'Время события'