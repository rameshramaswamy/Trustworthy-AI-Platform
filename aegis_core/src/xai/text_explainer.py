import torch
from captum.attr import LayerIntegratedGradients
from aegis_core.config.logging_config import logger

class TextExplainer:
    def __init__(self, model, embedding_layer):
        self.model = model
        self.lig = LayerIntegratedGradients(self.forward_func, embedding_layer)

    def forward_func(self, inputs, image_tensor):
        # Wrapper to make model compatible with Captum
        # Captum varies 'inputs' (text), keeps 'image_tensor' fixed
        return self.model(image_tensor, inputs)

    def explain(self, input_ids, image_tensor, target_class=0):
        """
        Returns attribution scores for each token.
        """
        self.model.eval()
        attributions, delta = self.lig.attribute(
            inputs=input_ids,
            additional_forward_args=(image_tensor,),
            target=target_class,
            return_convergence_delta=True
        )
        return attributions.sum(dim=-1).squeeze(0) # Aggregate embedding dim