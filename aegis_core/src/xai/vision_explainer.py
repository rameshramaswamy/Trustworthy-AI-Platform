import torch
import torch.nn.functional as F
import numpy as np
import cv2
from aegis_core.config.logging_config import logger

class GradCAM:
    """
    Gradient-weighted Class Activation Mapping (Grad-CAM) for Vision.
    Generates a heatmap highlighting important regions in the image.
    """
    def __init__(self, model, target_layer):
        self.model = model
        self.target_layer = target_layer
        self.gradients = None
        self.activations = None
        
        # Register Hooks
        self.target_layer.register_forward_hook(self.save_activation)
        self.target_layer.register_full_backward_hook(self.save_gradient)

    def save_activation(self, module, input, output):
        self.activations = output

    def save_gradient(self, module, grad_input, grad_output):
        self.gradients = grad_output[0]

    def generate_heatmap(self, image_tensor, text_tensor, class_idx=None):
        """
        Runs backward pass to compute gradients and generates heatmap.
        """
        self.model.eval()
        self.model.zero_grad()
        
        # Forward Pass
        output = self.model(image_tensor, text_tensor)
        
        if class_idx is None:
            # Default to the highest probability class
            class_idx = torch.argmax(output)

        # Backward Pass
        output[:, class_idx].backward()
        
        # Pool the gradients across the channels
        pooled_gradients = torch.mean(self.gradients, dim=[0, 2, 3])

        if pooled_gradients.dtype != activations.dtype:
          pooled_gradients = pooled_gradients.to(activations.dtype)  
      
        # Weight the activations by the gradients
        activations = self.activations.detach()
        for i in range(activations.shape[1]):
            activations[:, i, :, :] *= pooled_gradients[i]
            
        # Average the channels of the activations
        heatmap = torch.mean(activations, dim=1).squeeze()
        
        # ReLU on top of the heatmap (we only care about positive influence)
        heatmap = F.relu(heatmap)
        
        # Normalize heatmap
        if torch.max(heatmap) > 0:
            heatmap /= torch.max(heatmap)
            
        return heatmap.cpu().numpy()

def apply_heatmap_on_image(original_img_numpy, heatmap):
    """Overlays heatmap on original image"""
    heatmap = cv2.resize(heatmap, (original_img_numpy.shape[1], original_img_numpy.shape[0]))
    heatmap = np.uint8(255 * heatmap)
    heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
    
    # Superimpose
    superimposed = heatmap * 0.4 + original_img_numpy * 0.6
    return np.uint8(superimposed)