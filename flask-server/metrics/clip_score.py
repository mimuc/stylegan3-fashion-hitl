import torch
import clip
from PIL import Image
import sys
import os
import re
import csv
import numpy as np
from collections import defaultdict

# Configuration
USE_GPU = False
PATH = '../task-data'

def calculate_clip_score(text, image_paths):
    # Load the CLIP model and preprocessing function
    device = "cuda" if torch.cuda.is_available() and USE_GPU else "cpu"
    model, preprocess = clip.load("ViT-B/32", device=device)

    # Encode the text
    text_token = clip.tokenize([text]).to(device)
    with torch.no_grad():
        text_features = model.encode_text(text_token)
        text_features /= text_features.norm(dim=-1, keepdim=True)

    scores = {}

    # Encode each image and compute similarity
    for image_path in image_paths:
        try:
            image = preprocess(Image.open(image_path)).unsqueeze(0).to(device)
            with torch.no_grad():
                image_features = model.encode_image(image)
                image_features /= image_features.norm(dim=-1, keepdim=True)

            # Cosine similarity = CLIP score (scale to 0-100)
            similarity = (image_features @ text_features.T).item() * 100
            scores[image_path] = similarity
        except Exception as e:
            print(f"Error processing {image_path}: {e}")
            scores[image_path] = 0.0

    return scores

def clip_av_min_std_analysis():
   
    device = "cuda" if torch.cuda.is_available() and USE_GPU else "cpu"
    print(f"Using device: {device}")
    
    # Load CLIP model once
    model, preprocess = clip.load("ViT-B/32", device=device)
    
    IMG_RE = re.compile(r'^task10_it(\d+)_img(\d+)\.png$', re.I)
    
    iteration_scores = defaultdict(list)
    user_results = defaultdict(list)
    best_result = {'score': float('-inf'), 'user': None, 'iteration': None, 'filename': None}
    
    # Statistics tracking
    stats = {
        'total_texts': 0,
        'loaded_texts': 0,
        'failed_texts': 0,
        'total_comparisons': 0,
        'successful_comparisons': 0,
        'failed_images': 0
    }

    print("Loading task10 texts and calculating CLIP scores...")

    for uuid_folder in os.listdir(PATH):
        uuid_path = os.path.join(PATH, uuid_folder)
        if not os.path.isdir(uuid_path):
            continue
        
        # Load task10.txt for this user
        task10_txt_path = os.path.join(uuid_path, 'task10.txt')
        if not os.path.exists(task10_txt_path):
            print(f"Warning: No task10.txt found for user {uuid_folder}")
            continue
        
        try:
            with open(task10_txt_path, 'r', encoding='utf-8') as f:
                text_description = f.read().strip()
            stats['loaded_texts'] += 1
            print(f"Processing user {uuid_folder}: {text_description[:50]}...")
        except Exception as e:
            print(f"Error reading task10.txt for user {uuid_folder}: {e}")
            stats['failed_texts'] += 1
            continue
        
        stats['total_texts'] += 1
        
        # Process all task10 images for this user
        images_path = os.path.join(uuid_path, 'images')
        if not os.path.exists(images_path):
            continue
        
        # Encode text once for this user
        text_token = clip.tokenize([text_description]).to(device)
        with torch.no_grad():
            text_features = model.encode_text(text_token)
            text_features /= text_features.norm(dim=-1, keepdim=True)
        
        for filename in os.listdir(images_path):
            img_match = IMG_RE.match(filename)
            if img_match:
                iteration = int(img_match.group(1))
                img_id = int(img_match.group(2))
                
                stats['total_comparisons'] += 1
                
                try:
                    img_path = os.path.join(images_path, filename)
                    image = preprocess(Image.open(img_path)).unsqueeze(0).to(device)
                    
                    with torch.no_grad():
                        image_features = model.encode_image(image)
                        image_features /= image_features.norm(dim=-1, keepdim=True)
                    
                    # Calculate CLIP score (scale to 0-100)
                    similarity = (image_features @ text_features.T).item() * 100
                    
                    iteration_scores[iteration].append(similarity)
                    user_results[uuid_folder].append(similarity)
                    
                    # Track best result
                    if similarity > best_result['score']:
                        best_result = {
                            'score': similarity,
                            'user': uuid_folder,
                            'iteration': iteration,
                            'filename': filename
                        }
                    
                    stats['successful_comparisons'] += 1
                    
                    print(f"User {uuid_folder}, Iteration {iteration}: CLIP = {similarity:.3f}")
                    
                except Exception as e:
                    stats['failed_images'] += 1
                    print(f"Error processing {filename}: {e}")

    # Print statistics
    print(f"\n=== LOADING STATISTICS ===")
    print(f"Text files: {stats['loaded_texts']}/{stats['total_texts']} loaded")
    print(f"Comparisons: {stats['successful_comparisons']}/{stats['total_comparisons']} successful")
    print(f"Images failed: {stats['failed_images']}")

    # Best user analysis
    print(f"\n=== BEST USER ANALYSIS ===")
    print(f"Best single result: {best_result['score']:.6f}")
    print(f"User: {best_result['user']}")
    print(f"Iteration: {best_result['iteration']}")
    print(f"File: {best_result['filename']}")
    
    # Best average user
    if user_results:
        user_averages = {user: np.mean(scores) for user, scores in user_results.items()}
        best_avg_user = max(user_averages, key=user_averages.get)
        print(f"\nBest average user: {best_avg_user} (avg: {user_averages[best_avg_user]:.6f})")

    # Calculate averages by iteration
    print("\nCalculating averages...")
    iterations = sorted(iteration_scores.keys())
    avg_scores = []
    std_scores = []
    max_scores = []

    for iteration in iterations:
        scores = iteration_scores[iteration]
        if len(scores) > 0:
            avg_score = np.mean(scores)
            std_score = np.std(scores)
            max_score = np.max(scores)
            avg_scores.append(avg_score)
            std_scores.append(std_score)
            max_scores.append(max_score)
            print(f"Iteration {iteration}: avg CLIP = {avg_score:.3f} ± {std_score:.3f}, max = {max_score:.3f} (n={len(scores)})")

    # Save CSV data
    if len(avg_scores) > 0:
        csv_file = 'clip_avg_results.csv'
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Iteration', 'Avg_CLIP', 'Std_CLIP', 'Max_CLIP', 'Num_Samples'])
            for i, iteration in enumerate(iterations):
                writer.writerow([iteration, round(avg_scores[i], 6), round(std_scores[i], 6), 
                               round(max_scores[i], 6), len(iteration_scores[iteration])])
        print(f"Results saved to: {csv_file}")
        
        # Save best user results
        user_csv = 'best_user_clip_results.csv'
        with open(user_csv, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Best_Single_User', 'Best_Single_Score', 'Best_Single_Iteration', 'Best_Single_File'])
            writer.writerow([best_result['user'], best_result['score'], best_result['iteration'], best_result['filename']])
            if user_results:
                writer.writerow(['Best_Average_User', 'Best_Average_Score', '', ''])
                writer.writerow([best_avg_user, user_averages[best_avg_user], '', ''])
        print(f"Best user results saved to: {user_csv}")
    
        return avg_scores, std_scores, max_scores, iterations, stats, iteration_scores, user_results

def plot_clip_boxplot(iteration_scores):
    """Create boxplot showing CLIP score distribution by iteration"""
    import matplotlib.pyplot as plt
    
    if not iteration_scores:
        print("No iteration data available for plotting")
        return
    
    # Prepare data for boxplot
    iterations = sorted(iteration_scores.keys())
    data = [iteration_scores[iteration] for iteration in iterations]
    labels = [f'Iter {i}' for i in iterations]
    
    plt.figure(figsize=(12, 8))
    
    # Create boxplot
    box_plot = plt.boxplot(data, labels=labels, patch_artist=True)
    
    # Color the boxes with blue gradient
    colors = plt.cm.Blues(np.linspace(0.3, 1.0, len(iterations)))
    for patch, color in zip(box_plot['boxes'], colors):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    
    # Customize the plot
    plt.xlabel('Iteration', fontsize=14)
    plt.ylabel('CLIP Score', fontsize=14)
    plt.title('CLIP Score Distribution by Iteration', fontsize=16)
    plt.grid(True, alpha=0.3, axis='y')
    
    # Rotate x-axis labels if needed
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    plt.savefig('clip_scores_boxplot.png', dpi=600, bbox_inches='tight')
    print("CLIP scores boxplot saved to: clip_scores_boxplot.png")
    plt.show()
    
    # Print boxplot statistics
    print(f"\n=== BOXPLOT STATISTICS ===")
    for iteration in iterations:
        scores = iteration_scores[iteration]
        print(f"Iteration {iteration}: median={np.median(scores):.3f}, "
              f"Q1={np.percentile(scores, 25):.3f}, "
              f"Q3={np.percentile(scores, 75):.3f}, "
              f"range={np.min(scores):.3f}-{np.max(scores):.3f}")

def plot_clip_single_overall_boxplot(iteration_scores, user_results):
    """Create single boxplot showing overall CLIP score distribution with mean and SD"""
    import matplotlib.pyplot as plt
    
    if not iteration_scores:
        print("No iteration data available for plotting")
        return
    
    # Collect all scores from all iterations and users
    all_scores = []
    for scores in iteration_scores.values():
        all_scores.extend(scores)
    
    # Calculate overall statistics
    overall_mean = np.mean(all_scores)
    overall_std = np.std(all_scores)
    overall_median = np.median(all_scores)
    
    plt.figure(figsize=(8, 10))
    
    # Create single boxplot
    box_plot = plt.boxplot([all_scores], labels=['All CLIP Scores'], patch_artist=True,
                          boxprops=dict(facecolor='steelblue', alpha=0.7))

    # Add mean and SD lines
    plt.axhline(y=overall_mean, color='red', linestyle='--', linewidth=2, 
                label=f'Mean: {overall_mean:.2f}')
    plt.axhline(y=overall_mean + overall_std, color='orange', linestyle=':', linewidth=2,
                label=f'+1 SD: {overall_mean + overall_std:.2f}')
    plt.axhline(y=overall_mean - overall_std, color='orange', linestyle=':', linewidth=2,
                label=f'-1 SD: {overall_mean - overall_std:.2f}')
    plt.axhline(y=overall_median, color='green', linestyle='-', linewidth=2,
                label=f'Median: {overall_median:.2f}')
    
    plt.ylabel('CLIP Score', fontsize=14)
    plt.title('Overall CLIP Score Distribution', fontsize=12)
    plt.grid(True, alpha=0.3, axis='y')
    #plt.legend(fontsize=12)

    
    plt.tight_layout()
    plt.savefig('clip_overall_single_boxplot.png', dpi=600, bbox_inches='tight')
    print("Single overall CLIP boxplot saved to: clip_overall_single_boxplot.png")
    plt.show()
    
    print(f"\n=== OVERALL STATISTICS ===")
    print(f"Total samples: {len(all_scores)}")
    print(f"Mean: {overall_mean:.4f}")
    print(f"Standard deviation: {overall_std:.4f}")
    print(f"Median: {overall_median:.4f}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--analysis":
            clip_av_min_std_analysis()
        elif sys.argv[1] == "--boxplot":
            # Run analysis and create boxplot
            avg_scores, std_scores, max_scores, iterations, stats, iteration_scores, user_results = clip_av_min_std_analysis()
            plot_clip_boxplot(iteration_scores)
        elif sys.argv[1] == "--overall":
            # Run analysis and create single overall boxplot
            avg_scores, std_scores, max_scores, iterations, stats, iteration_scores, user_results = clip_av_min_std_analysis()
            plot_clip_single_overall_boxplot(iteration_scores, user_results)