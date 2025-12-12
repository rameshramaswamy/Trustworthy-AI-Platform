import torch
import torch.nn as nn
import torch.nn.functional as F

class AegisMultimodalNet(nn.Module):
    def __init__(self):
        super(AegisMultimodalNet, self).__init__()
        
        # --- Vision Branch (CNN) ---
        # Simulating a ResNet backbone
        self.vision_conv = nn.Sequential(
            nn.Conv2d(1, 16, kernel_size=3, padding=1), # Grayscale
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Flatten()
        )
        # 224x224 -> 112 -> 56. 56*56*32 = 100352 (Simplified for demo)
        self.vision_fc = nn.Linear(32 * 56 * 56, 128)
        
        # --- Text Branch (Simple Embedding) ---
        self.text_embedding = nn.Embedding(10000, 64) # Vocab size 10k
        self.text_lstm = nn.LSTM(64, 64, batch_first=True)
        self.text_fc = nn.Linear(64, 64)
        
        # --- Fusion ---
        self.fusion = nn.Linear(128 + 64, 64)
        self.classifier = nn.Linear(64, 1) # Probability of Disease

    def forward(self, image, text_ids):
        # Image Path
        v = self.vision_conv(image)
        v = F.relu(self.vision_fc(v))
        
        # Text Path
        t = self.text_embedding(text_ids)
        _, (t_n, _) = self.text_lstm(t) # Get last hidden state
        t = F.relu(self.text_fc(t_n.squeeze(0)))
        
        # Concatenate
        combined = torch.cat((v, t), dim=1)
        
        # Classify
        f = F.relu(self.fusion(combined))
        return torch.sigmoid(self.classifier(f))