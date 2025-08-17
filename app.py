# app.py

import os
from flask import Flask, render_template, request, redirect, url_for
from PIL import Image

# --- مكتبات المودل ---
import torch
import torch.nn as nn
import torchvision.models as models
import torchvision.transforms as transforms

# --- 1. تعريف بنية المودل (نسخ ولصق من كود التدريب) ---
# يجب أن تكون هذه البنية مطابقة تمامًا للمودل الذي تم تدريبه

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
        # استخدام مودل resnet50 المدرب مسبقًا
        self.network = models.resnet50(weights=None) # التعديل الأول هنا
        # استبدال الطبقة الأخيرة
        num_ftrs = self.network.fc.in_features
        self.network.fc = nn.Linear(num_ftrs, num_classes)

    def forward(self, xb):
        # التعديل الثاني هنا (تمت إزالة دالة سيجمويد)
        return self.network(xb)

# --- 2. إعدادات المودل والتصنيف ---

# قائمة الأصناف بالترتيب الأبجدي الصحيح
CLASSES = ['cardboard', 'glass', 'metal', 'paper', 'plastic', 'trash']
MODEL_PATH = 'garbage_classifier_model.pth'

# تعريف نفس التحويلات (Transformations) التي استخدمت في التدريب
transformations = transforms.Compose([
    transforms.Resize((256, 256)),
    transforms.ToTensor()
])

# تحديد الجهاز (CPU) لأن الخادم غالبًا لا يحتوي على GPU
device = torch.device('cpu')

# إنشاء نسخة من المودل وتحميل الأوزان المحفوظة
model = ResNet(num_classes=len(CLASSES))
model.load_state_dict(torch.load(MODEL_PATH, map_location=device))
model.to(device)
model.eval() # !! مهم جدًا: تحويل المودل إلى وضع التقييم

print("--- المودل جاهز للعمل ---")


# --- 3. دالة التصنيف الفعلية ---
def classify_image(image_path):
    """
    هذه الدالة تستقبل مسار الصورة وتقوم بتصنيفها باستخدام المودل.
    """
    try:
        # فتح الصورة
        image = Image.open(image_path).convert('RGB')
        
        # تطبيق التحويلات على الصورة
        image_tensor = transformations(image).unsqueeze(0) # إضافة بعد إضافي للـ batch
        image_tensor = image_tensor.to(device)
        
        # إيقاف حساب المشتقات لتسريع العملية
        with torch.no_grad():
            # الحصول على تنبؤات المودل
            outputs = model(image_tensor)
            # اختيار الصنف صاحب الاحتمالية الأعلى
            _, predicted_idx = torch.max(outputs, 1)
        
        # الحصول على اسم الصنف من القائمة
        predicted_class = CLASSES[predicted_idx.item()]
        
        return f"صنف النفايات: {predicted_class}"

    except Exception as e:
        print(f"حدث خطأ أثناء التصنيف: {e}")
        return "حدث خطأ أثناء معالجة الصورة"


# --- إعدادات فلاسك ---
app = Flask(__name__)
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


# --- مسارات (Routes) التطبيق ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/map')
def map_view():
    return render_template('map.html')

@app.route('/camera')
def camera_view():
    return render_template('camera.html')

@app.route('/classify', methods=['POST'])
def upload_and_classify():
    if 'photo' not in request.files:
        return "No photo part in the request", 400
    
    file = request.files['photo']
    if file.filename == '':
        return "No selected file", 400

    if file:
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)

        # --- استدعاء دالة التصنيف الجديدة ---
        classification_result = classify_image(filepath)

        return render_template('result.html', image_file=file.filename, result=classification_result)
    
    return redirect(url_for('camera_view'))

@app.route('/finish')
def finish_task():
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0',debug=True, port=5500)