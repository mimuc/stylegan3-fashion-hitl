import lpips
import numpy as np
import re
import os 
import matplotlib.pyplot as plt
from collections import defaultdict
import itertools
import csv
import seaborn as sns
import gc
from PIL import Image
import torch

# LPIPS DIVERSITY 
USE_GPU = False  
LPIPS_VERSION = '0.1'
PATH = '../task-data'

def robust_load_image(image_path):
    try:
        img = lpips.load_image(image_path)
        if img is not None:
            return lpips.im2tensor(img), False
    except:
        pass
    try:
        with Image.open(image_path) as pil_img:
            if pil_img.mode != 'RGB':
                pil_img = pil_img.convert('RGB')
            img_array = np.array(pil_img).astype(np.float32) / 127.5 - 1.0
            return torch.from_numpy(img_array).permute(2, 0, 1).unsqueeze(0), True
    except:
        return None, False

def lpips_diversity_analysis():
    loss_fn = lpips.LPIPS(net='alex', version=LPIPS_VERSION)
    if USE_GPU:
        loss_fn.cuda()

    IMG_RE = re.compile(r'^task(\d+)_it(\d+)_img(\d+)\.(png)$', re.I)

    # Store image PATHS instead of loaded images
    iteration_image_paths = defaultdict(lambda: defaultdict(list))

    print("Collecting image paths...")

    for uuid_folder in os.listdir(PATH):  
        uuid_path = os.path.join(PATH, uuid_folder)
        if not os.path.isdir(uuid_path):
            continue
        
        images_path = os.path.join(uuid_path, 'images')
        if not os.path.exists(images_path):
            continue
        
        print(f"Processing user: {uuid_folder}")

        for filename in os.listdir(images_path):
            img_match = IMG_RE.match(filename)
            if img_match:
                task_id = int(img_match.group(1))
                iteration = int(img_match.group(2))
                img_id = int(img_match.group(3))
                
                if task_id == 10:
                    continue
                    
                task_key = f"{uuid_folder}_task{task_id}"
                img_path = os.path.join(images_path, filename)
                
                # Store PATH instead of loading image
                iteration_image_paths[iteration][task_key].append(img_path)
                print(f"Found {filename}")

    print("Calculating LPIPS diversity between candidates...")

    all_diversity_data = []
    iteration_diversities = defaultdict(list)
    
    # Statistics tracking
    stats = {
        'total_comparisons': 0,
        'successful_comparisons': 0,
        'recovered_images': 0,
        'failed_images': 0,
        'corrupted_files': [],
        'corruption_by_iteration': defaultdict(lambda: {'total': 0, 'corrupted': 0})
    }

    for iteration in iteration_image_paths:
        print(f"\nProcessing iteration {iteration}...")
        
        for task_key, image_paths in iteration_image_paths[iteration].items():
            if len(image_paths) < 2:
                print(f"  {task_key}: Only {len(image_paths)} image(s), skipping")
                continue
            
            print(f"  {task_key}: Calculating diversity for {len(image_paths)} images...")
            
            pairwise_distances = []
            
            # Load images only when needed for comparison
            for i, j in itertools.combinations(range(len(image_paths)), 2):
                stats['total_comparisons'] += 1
                
                # Track corruption by iteration
                for path in [image_paths[i], image_paths[j]]:
                    iteration_from_path = int(re.search(r'it(\d+)', path).group(1))
                    stats['corruption_by_iteration'][iteration_from_path]['total'] += 1
                
                try:
                    # Robust load first image
                    img1, was_recovered1 = robust_load_image(image_paths[i])
                    if img1 is None:
                        stats['failed_images'] += 1
                        stats['corrupted_files'].append(image_paths[i])
                        stats['corruption_by_iteration'][int(re.search(r'it(\d+)', image_paths[i]).group(1))]['corrupted'] += 1
                        continue
                    
                    if was_recovered1:
                        stats['recovered_images'] += 1
                    
                    if USE_GPU: 
                        img1 = img1.cuda()
                    
                    # Robust load second image
                    img2, was_recovered2 = robust_load_image(image_paths[j])
                    if img2 is None:
                        stats['failed_images'] += 1
                        stats['corrupted_files'].append(image_paths[j])
                        stats['corruption_by_iteration'][int(re.search(r'it(\d+)', image_paths[j]).group(1))]['corrupted'] += 1
                        del img1
                        continue
                    
                    if was_recovered2:
                        stats['recovered_images'] += 1
                    
                    if USE_GPU: 
                        img2 = img2.cuda()
                    
                    # Calculate distance
                    dist = loss_fn.forward(img1, img2)
                    distance = dist.cpu().item()
                    pairwise_distances.append(distance)
                    stats['successful_comparisons'] += 1
                    
                    # Clean up immediately
                    del img1, img2, dist
                    if USE_GPU:
                        torch.cuda.empty_cache()
                    
                except Exception as e:
                    print(f"    Unexpected error comparing {os.path.basename(image_paths[i])} vs {os.path.basename(image_paths[j])}: {e}")
                    continue
            
            if len(pairwise_distances) > 0:
                task_diversity = np.mean(pairwise_distances)
                iteration_diversities[iteration].append(task_diversity)
                
                all_diversity_data.append({
                    'iteration': iteration,
                    'diversity': task_diversity,
                    'task': task_key
                })
                
                print(f"    diversity = {task_diversity:.3f} (from {len(pairwise_distances)} pairs)")
            else:
                print(f"    NO VALID PAIRS for {task_key}")
            
            # Force garbage collection after each task
            gc.collect()

    # Print detailed statistics
    print(f"\n=== ROBUST LOADING STATISTICS ===")
    print(f"Total comparisons attempted: {stats['total_comparisons']}")
    print(f"Successful comparisons: {stats['successful_comparisons']}")
    print(f"Images recovered from corruption: {stats['recovered_images']}")
    print(f"Images completely failed: {stats['failed_images']}")
    print(f"Success rate: {stats['successful_comparisons']/stats['total_comparisons']*100:.1f}%" if stats['total_comparisons'] > 0 else "No comparisons")
    
    print(f"\n=== CORRUPTION BY ITERATION ===")
    for iteration in sorted(stats['corruption_by_iteration'].keys()):
        data = stats['corruption_by_iteration'][iteration]
        corruption_rate = (data['corrupted'] / data['total'] * 100) if data['total'] > 0 else 0
        print(f"Iteration {iteration}: {corruption_rate:.1f}% corrupted ({data['corrupted']}/{data['total']})")
    
    if stats['corrupted_files']:
        print(f"\nCorrupted files (first 10):")
        for corrupted_file in stats['corrupted_files'][:10]:
            print(f"  {corrupted_file}")
        if len(stats['corrupted_files']) > 10:
            print(f"  ... and {len(stats['corrupted_files']) - 10} more")

    # Calculate statistics
    iterations = sorted(iteration_diversities.keys())
    avg_diversities = []
    std_diversities = []

    for iteration in iterations:
        diversities = iteration_diversities[iteration]
        if len(diversities) > 0:
            avg_div = np.mean(diversities)
            std_div = np.std(diversities)
            avg_diversities.append(avg_div)
            std_diversities.append(std_div)
            print(f"Iteration {iteration}: avg diversity = {avg_div:.3f} ± {std_div:.3f} (n={len(diversities)} tasks)")
            
    return iterations, avg_diversities, std_diversities, all_diversity_data, iteration_diversities, stats

def plot_diversity_simple(iterations, avg_diversities, std_diversities, all_diversity_data, iteration_diversities, stats):
    """Simplified plotting to avoid memory issues"""
    if len(avg_diversities) > 0:
        # Simple error bar plot only
        plt.figure(figsize=(12, 8))
        plt.errorbar(iterations, avg_diversities, yerr=std_diversities, 
                    marker='o', capsize=5, linewidth=2, markersize=8, color='blue')
        plt.xlabel('Iteration')
        plt.ylabel('Average LPIPS Diversity')
        plt.title(f'Average LPIPS Diversity Between Candidates vs Iteration\n(Recovery rate: {stats["recovered_images"]}/{stats["recovered_images"] + stats["failed_images"]} corrupted images recovered)')
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig('lpips_diversity_avg_results.png', dpi=300, bbox_inches='tight')
        print("Average diversity plot saved to: lpips_diversity_avg_results.png")
        plt.show()
        
def plot_diversity_scatter_from_csv(csv_file='lpips_diversity_results.csv'):
    """Create a beautiful scatter plot from existing diversity CSV"""
    import pandas as pd
    import matplotlib.pyplot as plt
    import numpy as np
    
    try:
        # Read the diversity data
        df = pd.read_csv(csv_file)
        
        iterations = df['Iteration'].values
        diversities = df['Diversity'].values
        
        # Get unique iterations and assign colors
        unique_iterations = sorted(df['Iteration'].unique())
        
        # Create different blue tones for each iteration
        colors = plt.cm.Blues(np.linspace(0.3, 1.0, len(unique_iterations)))
        
        plt.figure(figsize=(12, 8))
        
        # Plot each iteration with different blue shade
        for i, iteration in enumerate(unique_iterations):
            iteration_data = df[df['Iteration'] == iteration]
            x_vals = iteration_data['Iteration'].values
            y_vals = iteration_data['Diversity'].values
            
            # Add some random jitter to x-axis for better visualization
            x_jittered = x_vals + np.random.normal(0, 0.1, len(x_vals))
            
            plt.scatter(x_jittered, y_vals, 
                       color=colors[i], 
                       alpha=0.6, 
                       s=50,  # Circle size
                       edgecolors='white',
                       linewidth=0.5)

        plt.xlabel('Iteration', fontsize=14, xpad=15)
        plt.ylabel('LPIPS Diversity', fontsize=14, ypad=15)
        plt.title('LPIPS Diversity Distribution by Iteration', fontsize=16)
        plt.grid(True, alpha=0.3)
        
        # Customize legend
        plt.legend(loc='upper right', fontsize=10)
        
        # Set x-axis to show integer iterations
        plt.xticks(unique_iterations)
        
        plt.tight_layout()
        plt.savefig('lpips_diversity_scatter_colored.png', dpi=300, bbox_inches='tight')
        print("Colored diversity scatter plot saved to: lpips_diversity_scatter_colored.png")
        plt.show()
        
        # Print some statistics
        print(f"\n=== DIVERSITY SCATTER STATISTICS ===")
        for iteration in unique_iterations:
            iter_data = df[df['Iteration'] == iteration]['Diversity']
            print(f"Iteration {iteration}: {len(iter_data)} points, range {iter_data.min():.3f} - {iter_data.max():.3f}")
        
    except Exception as e:
        print(f"Error reading CSV: {e}")

def plot_diversity_scatter_from_csv(csv_file='lpips_diversity_results.csv'):
    """Create a beautiful scatter plot from existing diversity CSV with trend line"""
    import pandas as pd
    import matplotlib.pyplot as plt
    import numpy as np
    
    try:
        # Read the diversity data
        df = pd.read_csv(csv_file)
        
        iterations = df['Iteration'].values
        diversities = df['Diversity'].values
        
        # Get unique iterations and assign colors
        unique_iterations = sorted(df['Iteration'].unique())
        
        # Create different blue tones for each iteration
        colors = plt.cm.Blues(np.linspace(0.3, 1.0, len(unique_iterations)))
        
        plt.figure(figsize=(12, 8))
        
        # Plot each iteration with different blue shade
        for i, iteration in enumerate(unique_iterations):
            iteration_data = df[df['Iteration'] == iteration]
            x_vals = iteration_data['Iteration'].values
            y_vals = iteration_data['Diversity'].values
            
            # Add some random jitter to x-axis for better visualization
            x_jittered = x_vals + np.random.normal(0, 0.1, len(x_vals))
            
            plt.scatter(x_jittered, y_vals, 
                       color=colors[i], 
                       alpha=0.6, 
                       s=50,  # Circle size
                       edgecolors='white',
                       linewidth=0.5)
        
        # Add red trend line
        trend_coeffs = np.polyfit(iterations, diversities, 1)
        trend_line = np.poly1d(trend_coeffs)
        
        plt.plot(unique_iterations, trend_line(unique_iterations), '--', 
                linewidth=2, color='red', alpha=0.8, 
                label=f'Trend (slope={trend_coeffs[0]:.4f})')
        
        plt.xlabel('Iteration', fontsize=12, labelpad=15)
        plt.ylabel('LPIPS Diversity', fontsize=12, labelpad=15)
        plt.title('LPIPS Diversity Distribution by Iteration', fontsize=14)
        plt.grid(True, alpha=0.3)
        
        # Customize legend
        plt.legend(loc='upper right', fontsize=10)
        
        # Set x-axis to show integer iterations
        plt.xticks(unique_iterations)
        
        plt.tight_layout()
        plt.savefig('lpips_diversity_scatter_colored.png', dpi=600, bbox_inches='tight')
        print("Colored diversity scatter plot saved to: lpips_diversity_scatter_colored.png")
        plt.show()
        
        # Print some statistics
        print(f"\n=== DIVERSITY SCATTER STATISTICS ===")
        print(f"Trend line slope: {trend_coeffs[0]:.6f} (diversity change per iteration)")
        for iteration in unique_iterations:
            iter_data = df[df['Iteration'] == iteration]['Diversity']
            print(f"Iteration {iteration}: {len(iter_data)} points, range {iter_data.min():.3f} - {iter_data.max():.3f}")
        
    except Exception as e:
        print(f"Error reading CSV: {e}")
def plot_diversity_comprehensive(iterations, avg_diversities, std_diversities, all_diversity_data, iteration_diversities, stats):
    """Create both error bar and scatter plots"""
    if len(avg_diversities) > 0:
        # First create the error bar plot
        plot_diversity_simple(iterations, avg_diversities, std_diversities, all_diversity_data, iteration_diversities, stats)
        
        # Then create the scatter plot
        plot_diversity_scatter(iterations, avg_diversities, std_diversities, all_diversity_data, iteration_diversities, stats)
        
        # Save CSV data
        csv_file = 'lpips_diversity_results.csv'
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Iteration', 'Diversity', 'Task'])
            for data_point in all_diversity_data:
                writer.writerow([data_point['iteration'], round(data_point['diversity'], 6), data_point['task']])
        print(f"Detailed results saved to: {csv_file}")
        
        # Summary statistics
        csv_summary = 'lpips_diversity_summary.csv'
        with open(csv_summary, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Iteration', 'Avg_Diversity', 'Std_Diversity', 'Num_Tasks'])
            for i, iteration in enumerate(iterations):
                writer.writerow([iteration, round(avg_diversities[i], 6), round(std_diversities[i], 6), len(iteration_diversities[iteration])])
        print(f"Summary saved to: {csv_summary}")
        
        # Save corruption statistics by iteration
        csv_corruption = 'corruption_by_iteration.csv'
        with open(csv_corruption, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Iteration', 'Total_Images', 'Corrupted_Images', 'Corruption_Percent'])
            for iteration in sorted(stats['corruption_by_iteration'].keys()):
                data = stats['corruption_by_iteration'][iteration]
                corruption_rate = (data['corrupted'] / data['total'] * 100) if data['total'] > 0 else 0
                writer.writerow([iteration, data['total'], data['corrupted'], round(corruption_rate, 2)])
        print(f"Corruption by iteration saved to: {csv_corruption}")
        
    else:
        print("No diversity data found!")

# Run analysis
if __name__ == "__main__":
    import sys
    print("Starting robust diversity analysis...")
    #results = lpips_diversity_analysis()
    
    # # Check if user wants scatter plot
    # if len(sys.argv) > 1 and sys.argv[1] == "--scatter":
    #     print("Creating scatter plot...")
    #     plot_diversity_scatter(*results)
    # elif len(sys.argv) > 1 and sys.argv[1] == "--comprehensive":
    #     print("Creating comprehensive plots...")
    #     plot_diversity_comprehensive(*results)
    # else:
    #     print("Creating simple error bar plot (use --scatter for scatter plot or --comprehensive for both)...")
    #     plot_diversity_simple(*results)
    plot_diversity_scatter_from_csv(csv_file='lpips_diversity_results.csv')