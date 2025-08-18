from ultralytics import YOLO
import cv2

model = YOLO("ai_service/models/best.pt")
img = cv2.imread("images/test.jpg")
results = model(img)

for result in results:
    for box in result.boxes:
        print(box.cls, box.conf)
