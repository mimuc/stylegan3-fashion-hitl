
import os
import json
import random
import numpy as np
import torch
import PIL.Image
import gc

import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), './stylegan3')))
import legacy

class Model:
    def __init__(self):

        self.model_path = None
        self.model_name = None
        self.device = torch.device('cuda:1')
        self.G = None
        self.model_directory = './models'

    def load_model(self, model_path=None):
    
        if model_path is None:
            raise ValueError('Model path must be specified.')

        if not os.path.exists(self.model_directory):
          
            os.makedirs(self.model_directory)


        if model_path.startswith('http') or model_path.startswith('https'):
            # Check if model exists in the model directory
            model_path_local = os.path.join(self.model_directory, os.path.basename(model_path))
            # print(f'Checking if model exists locally at {model_path_local}...')
            if not os.path.exists(model_path_local):
                # print(f'Model not found locally. Downloading from {model_path}...')
                import wget
                self.model_path = wget.download(model_path, out=self.model_directory)
            else:
                # print(f'Using existing model at {os.path.join(self.model_directory, os.path.basename(model_path))}')
                self.model_path = os.path.join(self.model_directory, os.path.basename(model_path))
        else:
            self.model_path = model_path
            
        # print(f'Loading model from "{self.model_path}"...')
        self.model_name = os.path.basename(self.model_path)
        with open(self.model_path, 'rb') as f:
            self.G = legacy.load_network_pkl(f)['G_ema'].requires_grad_(False).to(self.device)

    def unload_model(self):
        if self.G is not None:
            del self.G
            self.G = None
            print(f'Model "{self.model_name}" unloaded.')
        else:
            print('No model is currently loaded.')

    def generate_image(self, z, truncation_psi=1.0, noise_mode='const', class_idx=None):
        """Generate image from Z-space (original method)"""
        if self.G is None:
            raise RuntimeError('Model not loaded. Call load_model() first.')

        z = torch.from_numpy(z).to(self.device)
        label = self.get_label(class_idx)
        img = self.G(z, label, truncation_psi=truncation_psi,
                noise_mode=noise_mode)
        img = (img.permute(0, 2, 3, 1) * 127.5 + 128)\
            .clamp(0, 255).to(torch.uint8)
        return PIL.Image.fromarray(img[0].cpu().numpy(), 'RGB')

    def generate_image_from_w(self, w, truncation_psi=1.0, noise_mode='const', class_idx=None):
        """Generate image from W-space (intermediate latent space)"""
        if self.G is None:
            raise RuntimeError('Model not loaded. Call load_model() first.')

        # W-space vectors are already in the intermediate latent space
        # so we skip the mapping network and go directly to synthesis
        w = torch.from_numpy(w).to(self.device, torch.float32)
        
        # Expand w to match the number of synthesis layers
        if w.dim() == 2:  # [batch_size, w_dim]
            w = w.unsqueeze(1).repeat([1, self.G.synthesis.num_ws, 1])  # [batch_size, num_ws, w_dim]
        
        # Apply truncation if needed
        if truncation_psi != 1.0 and hasattr(self.G.mapping, 'w_avg'):
            w = self.G.mapping.w_avg.lerp(w, truncation_psi)
        
        # Generate image directly from synthesis network
        img = self.G.synthesis(w, noise_mode=noise_mode)
        img = (img.permute(0, 2, 3, 1) * 127.5 + 128)\
            .clamp(0, 255).to(torch.uint8)
        return PIL.Image.fromarray(img[0].cpu().numpy(), 'RGB')
    
    def map_z_to_w(self, z, truncation_psi=1.0, class_idx=None):
        """Map Z-space vectors to W-space"""
        if self.G is None:
            raise RuntimeError('Model not loaded. Call load_model() first.')
            
        z = torch.from_numpy(z).to(self.device)
        label = self.get_label(class_idx)
        
        # Use the mapping network to convert z to w
        w = self.G.mapping(z, label, truncation_psi=truncation_psi)
        return w.cpu().numpy()

    def get_label(self, class_idx):
        if self.G is None:
            raise RuntimeError('Model not loaded. Call load_model() first.')

        label = torch.zeros([1, self.G.c_dim], device=self.device)
        if self.G.c_dim != 0:
            if class_idx is None:
                ctx.fail('Must specify class label with --class'\
                        'when using a conditional network')
            label[:, class_idx] = 1
        else:
            if class_idx is not None:
                print ('warn: --class=lbl ignored when running '\
                    'on an unconditional network')
        return label

    def get_model_name(self):
        if self.model_name is None:
            raise RuntimeError('Model not loaded. Call load_model() first.')

        return self.model_name


if __name__ == "__main__":
    m = Model()
    m.load_model(model_path='./models/network-snapshot-010000.pkl')
    img = m.generate_image(
        z=np.random.randn(1, 512),
        truncation_psi=0.7,
        noise_mode='const',
        class_idx=None
    )
    from datetime import datetime
    if not os.path.exists('./tmp'):
        os.makedirs('./tmp')
    img_path = f"./tmp/generated_image_{str(datetime.now().timestamp()).replace('.', '_')}.png"
    img.save(img_path)
    print(f"Image saved to {img_path}")