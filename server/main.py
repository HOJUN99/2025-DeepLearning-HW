from fastapi import FastAPI, File, UploadFile
from fastapi.responses import JSONResponse, FileResponse
from ultralytics import YOLO
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.efficientnet import preprocess_input
import tensorflow as tf
import numpy as np
import cv2
import os
import copy
import json

with open("dog_classes.json", "r") as f:
    DOG_CLASSES = json.load(f)

with open("cat_classes.json", "r") as f:
    CAT_CLASSES = json.load(f)    

app = FastAPI()

# 모델 로딩
yolo_model = YOLO("yolov8s.pt")
dog_model = load_model("dog_breed_classifier_transfer.keras")
cat_model = load_model("cat_breed_classifier_fineTurning_74.keras")

def calculate_iou(box1, box2):
    x1, y1, x2, y2 = box1
    x1_p, y1_p, x2_p, y2_p = box2

    xi1 = max(x1, x1_p)
    yi1 = max(y1, y1_p)
    xi2 = min(x2, x2_p)
    yi2 = min(y2, y2_p)
    inter_area = max(0, xi2 - xi1) * max(0, yi2 - yi1)

    box1_area = (x2 - x1) * (y2 - y1)
    box2_area = (x2_p - x1_p) * (y2_p - y1_p)
    union_area = box1_area + box2_area - inter_area

    if union_area == 0:
        return 0
    else:
        return inter_area / union_area

def convnext_preprocess(x):
    x = tf.image.convert_image_dtype(x, tf.float32)  # 0~255 uint8 -> 0~1 float32
    mean = tf.constant([0.485, 0.456, 0.406], shape=[1,1,3])
    std = tf.constant([0.229, 0.224, 0.225], shape=[1,1,3])
    x = (x - mean) / std
    return x

@app.post("/classifier")
async def classify_dogs(file: UploadFile = File(...)):
    contents = await file.read()
    np_arr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    height, width = image.shape[:2]

    cat_results = yolo_model.predict(
        source=image, 
        verbose=False,
        classes=[15],
    )
    dog_results = yolo_model.predict(
        source=image, 
        verbose=False,
        classes=[16],
        conf=0.5,    # 예측 신뢰도 threshold
    )

    results = dog_results + cat_results

    breed_results = []
    final_predictions = []
    final_boxes = []

    for r in results:
        for box in r.boxes:
            cls_id = int(box.cls.item())
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(width, x2), min(height, y2)

            if x2 <= x1 or y2 <= y1:
                continue
            
            new_box = (x1, y1, x2, y2)

            is_duplicate = False

            for fb in final_boxes:
                iou = calculate_iou(new_box, fb)
                if iou > 0.9:
                    is_duplicate = True
                    break

            if is_duplicate:
                continue  # 중복이니 건너뜀

            # 여기까지 왔으면 중복 아님
            final_boxes.append(new_box)
            
            cropped = image[y1:y2, x1:x2]
            
            if cropped.size == 0:
                continue

            try:
                resized = cv2.resize(cropped, (224, 224))
                input_img = tf.convert_to_tensor(resized, dtype=tf.float32)
                input_img = convnext_preprocess(input_img)
                input_img = np.expand_dims(input_img, axis=0) 
                
                if cls_id == 15:
                    print("cat")
                    pred = cat_model.predict(input_img)
                    breed = CAT_CLASSES[np.argmax(pred)]
                    print(breed)
                
                elif cls_id == 16:
                    print('dog')
                    pred = dog_model.predict(input_img)
                    breed = DOG_CLASSES[np.argmax(pred)]
                    print(breed)
                
                else :
                    breed = "unknown"

            except Exception as e:
                print("품종 예측 중 오류:", e)
                breed = "unknown"

            breed_results.append(breed)
            final_predictions.append((breed, new_box))

    for breed, (x1, y1, x2, y2) in final_predictions:
        cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(image, breed, (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)

    # Save result image
    cv2.imwrite("result.png", image)

    return JSONResponse(content={
        "result_image": "/result.png",
        "breeds": breed_results
    })


@app.get("/result.png")
async def get_result_image():
    return FileResponse("result.png", media_type="image/png")
