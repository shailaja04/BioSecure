import cv2
import numpy as np
import json
import base64

def extract_features(image_data, is_base64=False):
    """
    Takes image data, detects a face using OpenCV, 
    and returns a standardized face template (as a JSON string).
    """
    if is_base64:
        header, encoded = image_data.split(",", 1)
        nparr = np.frombuffer(base64.b64decode(encoded), np.uint8)
    else:
        nparr = np.frombuffer(image_data, np.uint8)

    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

    if img is None:
        return None, "Invalid image format."

    cv2.imwrite("debug_received_image.jpg", img)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')

    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(40, 40))

    if len(faces) == 0:
        return None, "No face detected. Please ensure your face is clearly visible."
    
    if len(faces) > 1:
        return None, "Multiple faces detected. Please ensure only one face is in the frame."

    x, y, w, h = faces[0]
    cropped_face = gray[y:y+h, x:x+w]

    resized_face = cv2.resize(cropped_face, (100, 100))

    flattened_face = resized_face.flatten().tolist()

    face_template_str = json.dumps(flattened_face)

    return face_template_str, "Face extracted successfully."

def compare_faces(stored_template_str, live_image_data, threshold=3000, is_base64=False):
    """
    Compares a stored template with a live login image.
    Returns True if they match, False otherwise.
    """
    live_template_str, msg = extract_features(live_image_data, is_base64=is_base64)
    
    if not live_template_str:
        return False, msg

    stored_template = np.array(json.loads(stored_template_str))
    live_template = np.array(json.loads(live_template_str))

    distance = np.linalg.norm(stored_template - live_template)

    if distance < threshold:
        return True, "Face matched successfully!"
    else:
        return False, "Face did not match."
    
def find_matching_face(live_image_data, stored_faces_list, threshold=3000):
    """
    Takes a live image (Base64 from webcam) and a list of stored faces from the DB.
    stored_faces_list should be a list of tuples: (user_id, face_template_str)
    Returns the user_id if a match is found, otherwise None.
    """
    live_template_str, msg = extract_features(live_image_data, is_base64=True)
    
    if not live_template_str:
        return None, msg

    live_template = np.array(json.loads(live_template_str))
    
    best_match_id = None
    lowest_distance = float('inf')

    for user_id, stored_template_str in stored_faces_list:
        stored_template = np.array(json.loads(stored_template_str))
        distance = np.linalg.norm(stored_template - live_template)
        
        if distance < lowest_distance:
            lowest_distance = distance
            best_match_id = user_id

    if lowest_distance < threshold:
        return best_match_id, "Face matched successfully!"
    else:
        return None, "Face not recognized. Access Denied."