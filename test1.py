from ultralytics import YOLO
m = YOLO('ai_service/models/best.pt')
print('names:', m.names)   # или m.model.names
