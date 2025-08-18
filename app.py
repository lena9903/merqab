import os
from flask import Flask, render_template, request, redirect, url_for
from PIL import Image
import json

# --- Push Notification Library ---
from pywebpush import webpush, WebPushException

# --- Machine Learning Libraries ---
import torch
import torch.nn as nn
import torch.nn.functional as F
import torchvision.models as models
import torchvision.transforms as transforms

# --- 1. Model Definition ---
class ImageClassificationBase(nn.Module):
    def training_step(self, batch):
        images, labels = batch
        out = self(images)
        loss = F.cross_entropy(out, labels)
        return loss

    def validation_step(self, batch):
        images, labels = batch
        out = self(images)
        loss = F.cross_entropy(out, labels)
        acc = accuracy(out, labels)
        return {'val_loss': loss.detach(), 'val_acc': acc}

    def validation_epoch_end(self, outputs):
        batch_losses = [x['val_loss'] for x in outputs]
        epoch_loss = torch.stack(batch_losses).mean()
        batch_accs = [x['val_acc'] for x in outputs]
        epoch_acc = torch.stack(batch_accs).mean()
        return {'val_loss': epoch_loss.item(), 'val_acc': epoch_acc.item()}

    def epoch_end(self, epoch, result):
        print("Epoch {}: train_loss: {:.4f}, val_loss: {:.4f}, val_acc: {:.4f}".format(
            epoch+1, result['train_loss'], result['val_loss'], result['val_acc']))

class ResNet(ImageClassificationBase):
    def __init__(self, num_classes):
        super().__init__()
        self.network = models.resnet50(weights=None)
        num_ftrs = self.network.fc.in_features
        self.network.fc = nn.Linear(num_ftrs, num_classes)

    def forward(self, xb):
        return self.network(xb)

# --- 2. Model and Classification Setup ---
CLASSES = ['cardboard', 'glass', 'metal', 'paper', 'plastic', 'trash']
MODEL_PATH = 'garbage_classifier_model.pth'

transformations = transforms.Compose([
    transforms.Resize((256, 256)),
    transforms.ToTensor()
])
device = torch.device('cpu')
model = ResNet(num_classes=len(CLASSES))
model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
model.to(device)
model.eval()
print("--- Model is ready ---")

def classify_image(image_path):
    try:
        image = Image.open(image_path).convert('RGB')
        image_tensor = transformations(image).unsqueeze(0).to(device)
        with torch.no_grad():
            outputs = model(image_tensor)
            _, predicted_idx = torch.max(outputs, 1)
        predicted_class = CLASSES[predicted_idx.item()]
        return f"Waste class: {predicted_class}"
    except Exception as e:
        print(f"Classification error: {e}")
        return "Error processing image"

# --- 3. Flask App and Push Notification Setup ---
app = Flask(__name__)
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# !! IMPORTANT: Replace with your generated VAPID keys !!
VAPID_PRIVATE_KEY = "MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgGD4eLIR1cyeDw70+Q9zYLx7yA81zkmJrd+kaDknmYyOhRANCAARwBik6vESfMrIZtGDG+RdZSenJBkrGhCfj3ZHvE6GvpBrT51qa2mPwB/8BbF2+tZN0QmL1DeBqRCgQL6DfNzNm"
VAPID_CLAIMS = {
    "sub": "mailto:your-email@example.com" # Use your email
}

# In a real app, save subscriptions to a database.
# For this example, we'll just save the last one in memory.
user_subscription = None

# --- 4. Standard App Routes ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/map')
def map_view():
    trash_location_data = {
        "lat": 21.4163,
        "lon": 39.8659,
        "name": "Waste Location - Al Azizia, Makkah"
    }
    return render_template('map.html', location=trash_location_data)

@app.route('/camera')
def camera_view():
    return render_template('camera.html')

@app.route('/classify', methods=['POST'])
def upload_and_classify():
    if 'photo' not in request.files: return "No photo part", 400
    file = request.files['photo']
    if file.filename == '': return "No selected file", 400
    if file:
        if not os.path.exists(app.config['UPLOAD_FOLDER']): os.makedirs(app.config['UPLOAD_FOLDER'])
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)
        classification_result = classify_image(filepath)
        return render_template('result.html', image_file=file.filename, result=classification_result)
    return redirect(url_for('camera_view'))

@app.route('/finish')
def finish_task():
    return redirect(url_for('index'))

# --- 5. NEW: Push Notification Routes ---
@app.route('/subscribe', methods=['POST'])
def subscribe():
    global user_subscription
    subscription_data = request.get_json()
    if not subscription_data:
        return "Error: No subscription data", 400
    
    user_subscription = subscription_data
    print("Received subscription.")
    return "Subscribed successfully", 200

@app.route('/send-notification')
def send_notification():
    if user_subscription is None:
        return "No user is subscribed.", 404

    message_data = {
        "title": "New Alert!",
        "body": "Waste has been detected in Al Azizia.",
        "url": "/map"
    }
    
    try:
        webpush(
            subscription_info=user_subscription,
            data=json.dumps(message_data),
            vapid_private_key=VAPID_PRIVATE_KEY,
            vapid_claims=VAPID_CLAIMS
        )
        return "Notification sent!", 200
    except WebPushException as ex:
        print("Error sending notification: {}".format(ex))
        return "Error sending notification", 500

# --- 6. Run the App ---
if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True, port=5500)