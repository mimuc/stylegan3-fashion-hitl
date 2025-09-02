#!/usr/bin/env python3
"""
Script to check the actual dimensions of your StyleGAN3 model
"""
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../gen-server/stylegan3')))
import legacy
import torch

def check_model_dimensions(model_path):
    """Check the actual Z and W dimensions of the model"""
    try:
        print(f"Loading model: {model_path}")
        
        with open(model_path, 'rb') as f:
            data = legacy.load_network_pkl(f)
            G = data['G_ema']
        
        print(f"Model loaded successfully!")
        print(f"Generator type: {type(G).__name__}")
        
        # Check Z dimension
        z_dim = G.z_dim
        print(f"Z_DIM (input noise): {z_dim}")
        
        # Check W dimension
        w_dim = G.mapping.w_dim
        print(f"W_DIM (intermediate latent): {w_dim}")
        
        # Check number of W layers
        num_ws = G.mapping.num_ws
        print(f"NUM_WS (number of w layers): {num_ws}")
        
        # Check synthesis network info
        print(f"Synthesis network type: {type(G.synthesis).__name__}")
        
        return z_dim, w_dim, num_ws
        
    except Exception as e:
        print(f"Error loading model: {e}")
        return None, None, None

if __name__ == "__main__":
    model_path = "../gen-server/models/network-snapshot-010000.pkl"
    
    if not os.path.exists(model_path):
        print(f"Model not found at: {model_path}")
        print("Please check the path or download the model")
    else:
        z_dim, w_dim, num_ws = check_model_dimensions(model_path)
        
        if z_dim and w_dim:
            print("\n" + "="*50)
            print("RECOMMENDED CONFIG.PY SETTINGS:")
            print("="*50)
            print(f"Z_DIM = {z_dim}")
            print(f"W_DIM = {w_dim}")
            print(f"NUM_WS = {num_ws}")
            print("="*50)
