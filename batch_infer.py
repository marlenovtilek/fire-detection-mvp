# batch_infer.py
import sys, os, csv
from pathlib import Path
from ultralytics import YOLO
import cv2

def run(folder_in, folder_out, conf_thresh=0.25):
    model = YOLO('ai_service/models/best.pt')
    p_in = Path(folder_in)
    p_out = Path(folder_out); p_out.mkdir(parents=True, exist_ok=True)
    csv_path = p_out / 'detections.csv'
    with open(csv_path, 'w', newline='') as cf:
        writer = csv.writer(cf)
        writer.writerow(['image','class','conf','x1','y1','x2','y2'])
        for img_path in sorted(p_in.glob('*.*')):
            if img_path.suffix.lower() not in ('.jpg','.jpeg','.png','.bmp'):
                continue
            res = model.predict(source=str(img_path), conf=conf_thresh, verbose=False)
            r = res[0]
            img = cv2.imread(str(img_path))
            if hasattr(r, 'boxes') and r.boxes is not None and len(r.boxes) > 0:
                for b in r.boxes:
                    xy = b.xyxy[0].tolist() if hasattr(b, 'xyxy') else b.xyxy
                    conf = float(b.conf[0]) if hasattr(b, 'conf') else float(b.conf)
                    cls = int(b.cls[0]) if hasattr(b, 'cls') else int(b.cls)
                    x1,y1,x2,y2 = map(int, xy[:4])
                    writer.writerow([img_path.name, cls, conf, x1,y1,x2,y2])
                    cv2.rectangle(img,(x1,y1),(x2,y2),(0,0,255),2)
                    cv2.putText(img, f'{cls}:{conf:.2f}', (x1, max(y1-6,0)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,255,0),1)
            out_path = p_out / img_path.name
            cv2.imwrite(str(out_path), img)
            print('processed', img_path.name)
    print('Saved results to', csv_path)

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Usage: python batch_infer.py <input_folder> <output_folder> [conf]')
        sys.exit(1)
    run(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv)>3 else 0.25)
