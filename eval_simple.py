# eval_simple.py
import sys, math
import csv
from pathlib import Path

def xywh_to_xyxy(box, W, H):
    # box: [x_center, y_center, w, h] normalized
    cx,cy,w,h = box
    x1 = (cx - w/2)*W
    y1 = (cy - h/2)*H
    x2 = (cx + w/2)*W
    y2 = (cy + h/2)*H
    return [x1,y1,x2,y2]

def iou(a,b):
    x1 = max(a[0], b[0]); y1 = max(a[1], b[1])
    x2 = min(a[2], b[2]); y2 = min(a[3], b[3])
    iw = max(0, x2-x1); ih = max(0, y2-y1)
    inter = iw*ih
    areaA = max(0,(a[2]-a[0]))*max(0,(a[3]-a[1]))
    areaB = max(0,(b[2]-b[0]))*max(0,(b[3]-b[1]))
    union = areaA + areaB - inter
    return inter/union if union>0 else 0

def load_labels(label_folder):
    d = {}
    for f in Path(label_folder).glob('*.txt'):
        name = f.stem
        lines = [l.strip() for l in f.read_text().splitlines() if l.strip()]
        boxes=[]
        for L in lines:
            parts = L.split()
            cls = int(parts[0]); vals = list(map(float, parts[1:5]))
            # we don't know image W,H here; will assume same size as predictions or provide a mapping
            boxes.append((cls, vals))
        d[name] = boxes
    return d

def load_preds(csv_path):
    preds = {}
    with open(csv_path, newline='') as cf:
        r = csv.reader(cf)
        next(r)
        for row in r:
            img, cls, conf, x1,y1,x2,y2 = row
            preds.setdefault(Path(img).stem, []).append((int(cls), float(conf), [float(x1),float(y1),float(x2),float(y2)]))
    return preds

# NOTE: This simple script assumes labels are normalised but we don't know width/height.
# Best to use images of same size or modify to read image size.

if __name__ == '__main__':
    if len(sys.argv) < 5:
        print('Usage: python eval_simple.py <images_folder> <labels_folder> <pred_csv> <iou_thresh> <conf_thresh>')
        sys.exit(1)
    imgs = Path(sys.argv[1])
    labels = Path(sys.argv[2])
    preds_csv = sys.argv[3]
    iou_thr = float(sys.argv[4])
    conf_thr = float(sys.argv[5]) if len(sys.argv)>5 else 0.25

    import cv2
    gt = load_labels(labels)
    preds = load_preds(preds_csv)

    TP=FP=FN=0
    for imgf in imgs.glob('*.*'):
        stem = imgf.stem
        H,W = cv2.imread(str(imgf)).shape[:2]
        gt_boxes = []
        for cls,vals in gt.get(stem,[]):
            gt_boxes.append((cls, xywh_to_xyxy(vals,W,H)))
        pr_boxes = []
        for cls,conf,xy in preds.get(stem,[]):
            if conf < conf_thr: continue
            pr_boxes.append((cls, xy))
        matched_gt = set()
        for p_cls, p_box in pr_boxes:
            best_iou = 0; best_idx = -1
            for i,(g_cls,g_box) in enumerate(gt_boxes):
                if i in matched_gt: continue
                if p_cls != g_cls: continue
                iouv = iou(p_box, g_box)
                if iouv > best_iou:
                    best_iou = iouv; best_idx = i
            if best_iou >= iou_thr:
                TP += 1
                matched_gt.add(best_idx)
            else:
                FP += 1
        FN += (len(gt_boxes) - len(matched_gt))
    prec = TP / (TP+FP) if TP+FP>0 else 0
    rec = TP / (TP+FN) if TP+FN>0 else 0
    print('TP',TP,'FP',FP,'FN',FN,'precision',prec,'recall',rec)
