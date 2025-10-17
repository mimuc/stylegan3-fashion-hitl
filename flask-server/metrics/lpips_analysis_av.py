import lpips
import numpy as np
import re
import os 
import matplotlib.pyplot as plt
from collections import defaultdict
import csv
from PIL import Image
import torch

# LPIPS AVERAGE 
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
def lpips_av_min_std_analysis():
    loss_fn = lpips.LPIPS(net='alex', version=LPIPS_VERSION)
    if USE_GPU:
        loss_fn.cuda()

    IMG_RE = re.compile(r'^task(\d+)_it(\d+)_img(\d+)\.(png)$', re.I)
    TARGET_RE = re.compile(r'^task(\d+)_target\.(png)$', re.I)

    iteration_distances = defaultdict(list)
    target_images = {}
    
    # ADD THESE LINES FOR BEST USER TRACKING
    best_result = {'distance': float('inf'), 'user': None, 'task': None, 'iteration': None, 'filename': None}
    user_results = defaultdict(list)  # user -> list of distances
    user_task_results = defaultdict(lambda: defaultdict(list))  # user -> task -> list of distances
    
    # Statistics tracking
    stats = {
        'total_targets': 0,
        'loaded_targets': 0,
        'failed_targets': 0,
        'total_comparisons': 0,
        'successful_comparisons': 0,
        'recovered_images': 0,
        'failed_images': 0,
        'corruption_by_iteration': defaultdict(lambda: {'total': 0, 'corrupted': 0})
    }

    print("Loading target images...")

    for uuid_folder in os.listdir(PATH):  
        uuid_path = os.path.join(PATH, uuid_folder)
        if not os.path.isdir(uuid_path):
            continue
        
        images_path = os.path.join(uuid_path, 'images')
        if not os.path.exists(images_path):
            continue
        
        print(f"Processing user: {uuid_folder}")

        for filename in os.listdir(images_path):
            target_match = TARGET_RE.match(filename)
            if target_match:
                task_id = int(target_match.group(1))
                
                # Skip task 10
                if task_id == 10:
                    continue
                    
                target_key = f"{uuid_folder}_task{task_id}"
                target_path = os.path.join(images_path, filename)
                stats['total_targets'] += 1
                
                try:
                    target_img, was_recovered = robust_load_image(target_path)
                    if target_img is not None:
                        if USE_GPU: 
                            target_img = target_img.cuda()
                        target_images[target_key] = target_img
                        stats['loaded_targets'] += 1
                        if was_recovered:
                            stats['recovered_images'] += 1
                        print(f"Loaded target for {target_key}")
                    else:
                        stats['failed_targets'] += 1
                        print(f"Failed to load target {target_path}")
                except Exception as e:
                    stats['failed_targets'] += 1
                    print(f"Error loading target {target_path}: {e}")

    print(f"Loaded {len(target_images)} target images (success rate: {stats['loaded_targets']}/{stats['total_targets']})")
    print("Calculating LPIPS distances...")

    for uuid_folder in os.listdir(PATH):
        uuid_path = os.path.join(PATH, uuid_folder)
        if not os.path.isdir(uuid_path):
            continue
        
        images_path = os.path.join(uuid_path, 'images')
        if not os.path.exists(images_path):
            continue
        
        print(f"Processing generated images for user: {uuid_folder}")
        
        for filename in os.listdir(images_path): 
            img_match = IMG_RE.match(filename)
            if img_match:
    c
                if target_key in target_images:
                    stats['total_comparisons'] += 1
                    stats['corruption_by_iteration'][iteration]['total'] += 1
                    
                    try:
                        img_path = os.path.join(images_path, filename)
                        generated_img, was_recovered = robust_load_image(img_path)
                        
                        if generated_img is None:
                            stats['failed_images'] += 1
                            stats['corruption_by_iteration'][iteration]['corrupted'] += 1
                            print(f"Failed to load {filename}")
                            continue
                        
                        if was_recovered:
                            stats['recovered_images'] += 1
                        
                        if USE_GPU:  
                            generated_img = generated_img.cuda()
                        
                        target_img = target_images[target_key]
                        dist = loss_fn.forward(generated_img, target_img)
                        distance = dist.cpu().item()
                        
                        iteration_distances[iteration].append(distance)
                        
                        # ADD THESE LINES FOR BEST USER TRACKING
                        user_results[uuid_folder].append(distance)
                        user_task_results[uuid_folder][task_id].append(distance)  # Track by task
                        if distance < best_result['distance']:
                            best_result = {
                                'distance': distance,
                                'user': uuid_folder,
                                'task': task_id,
                                'iteration': iteration,
                                'filename': filename
                            }
                        
                        stats['successful_comparisons'] += 1
                        
                        print(f"User {uuid_folder}, Task {task_id}, Iteration {iteration}: LPIPS = {distance:.3f}")
                        
                        # Clean up
                        del generated_img, dist
                        if USE_GPU:
                            torch.cuda.empty_cache()
                        
                    except Exception as e:
                        stats['failed_images'] += 1
                        stats['corruption_by_iteration'][iteration]['corrupted'] += 1
                        print(f"Error processing {filename}: {e}")
                else:
                    print(f"Warning: No target found for {target_key}")

    # Print statistics
    print(f"\n=== LOADING STATISTICS ===")
    print(f"Target images: {stats['loaded_targets']}/{stats['total_targets']} loaded")
    print(f"Comparisons: {stats['successful_comparisons']}/{stats['total_comparisons']} successful")
    print(f"Images recovered: {stats['recovered_images']}")
    print(f"Images failed: {stats['failed_images']}")
    
    print(f"\n=== CORRUPTION BY ITERATION ===")
    for iteration in sorted(stats['corruption_by_iteration'].keys()):
        data = stats['corruption_by_iteration'][iteration]
        corruption_rate = (data['corrupted'] / data['total'] * 100) if data['total'] > 0 else 0
        print(f"Iteration {iteration}: {corruption_rate:.1f}% corrupted ({data['corrupted']}/{data['total']})")

    # ADD BEST USER ANALYSIS
    print(f"\n=== BEST USER ANALYSIS ===")
    print(f"Best single result: {best_result['distance']:.6f}")
    print(f"User: {best_result['user']}")
    print(f"Task: {best_result['task']}, Iteration: {best_result['iteration']}")
    print(f"File: {best_result['filename']}")
    
    # Best average user
    user_averages = {user: np.mean(distances) for user, distances in user_results.items()}
    best_avg_user = min(user_averages, key=user_averages.get)
    print(f"\nBest average user: {best_avg_user} (avg: {user_averages[best_avg_user]:.6f})")

    # Calculate averages and create plot
    print("\nCalculating averages...")
    iterations = sorted(iteration_distances.keys())
    avg_distances = []
    std_distances = []
    min_distances = []

    for iteration in iterations:
        distances = iteration_distances[iteration]
        if len(distances) > 0:
            avg_dist = np.mean(distances)
            std_dist = np.std(distances)
            min_dist = np.min(distances)
            avg_distances.append(avg_dist)
            std_distances.append(std_dist)
            min_distances.append(min_dist)
            print(f"Iteration {iteration}: avg LPIPS = {avg_dist:.3f} ± {std_dist:.3f}, min = {min_dist:.3f} (n={len(distances)})")
    
    # Save CSV data HERE (in analysis function)
    if len(avg_distances) > 0:
        csv_file = 'lpips_avg_results.csv'
        with open(csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Iteration', 'Avg_LPIPS', 'Std_LPIPS', 'Min_LPIPS', 'Num_Samples'])
            for i, iteration in enumerate(iterations):
                writer.writerow([iteration, round(avg_distances[i], 6), round(std_distances[i], 6), 
                               round(min_distances[i], 6), len(iteration_distances[iteration])])
        print(f"Results saved to: {csv_file}")
        
        # ADD BEST USER CSV
        user_csv = 'best_user_results.csv'
        with open(user_csv, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Best_Single_User', 'Best_Single_Distance', 'Best_Single_Task', 'Best_Single_Iteration', 'Best_Single_File'])
            writer.writerow([best_result['user'], best_result['distance'], best_result['task'], best_result['iteration'], best_result['filename']])
            writer.writerow(['Best_Average_User', 'Best_Average_Distance', '', '', ''])
            writer.writerow([best_avg_user, user_averages[best_avg_user], '', '', ''])
        print(f"Best user results saved to: {user_csv}")
        
        # Save corruption statistics
        csv_corruption = 'lpips_avg_corruption_by_iteration.csv'
        with open(csv_corruption, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Iteration', 'Total_Images', 'Corrupted_Images', 'Corruption_Percent'])
            for iteration in sorted(stats['corruption_by_iteration'].keys()):
                data = stats['corruption_by_iteration'][iteration]
                corruption_rate = (data['corrupted'] / data['total'] * 100) if data['total'] > 0 else 0
                writer.writerow([iteration, data['total'], data['corrupted'], round(corruption_rate, 2)])
        print(f"Corruption statistics saved to: {csv_corruption}")
    
    # Add user progression analysis using the collected data
    analyze_user_progression_from_results(user_task_results)
    
    return avg_distances, std_distances, min_distances, iterations, stats, iteration_distances

def plot_from_csv(csv_file='lpips_avg_results.csv'):
    """Create plots independently from existing CSV file"""
    import pandas as pd
    
    try:
        # Read CSV data
        df = pd.read_csv(csv_file)
        
        iterations = df['Iteration'].values
        avg_distances = df['Avg_LPIPS'].values
        std_distances = df['Std_LPIPS'].values
        min_distances = df['Min_LPIPS'].values
        num_samples = df['Num_Samples'].values
        
        std_errors = std_distances / np.sqrt(num_samples)
        
        trend_coeffs = np.polyfit(iterations, avg_distances, 1)
        trend_line = np.poly1d(trend_coeffs)
        
        # Enhanced Average plot
        # plt.figure(figsize=(14, 8))
        # plt.plot(iterations, avg_distances, 'o-', linewidth=2, markersize=4, 
        #         color='darkblue', label='Average LPIPS', zorder=3)
        
        # # Standard error band (blue, narrower)
        # plt.fill_between(iterations, 
        #                 avg_distances - std_errors,
        #                 avg_distances + std_errors,
        #                 alpha=0.4, color='blue', label='Standard Error (±SE)', zorder=1)
        
        # # Standard deviation band (light blue, wider)
        # plt.fill_between(iterations, 
        #                 avg_distances - std_distances,
        #                 avg_distances + std_distances,
        #                 alpha=0.2, color='lightblue', label='Standard Deviation (±SD)', zorder=0)
        
        # # Trend line (red dashed)
        # plt.plot(iterations, trend_line(iterations), '--', linewidth=2, 
        #         color='red', alpha=0.8, label=f'Linear Trend (slope={trend_coeffs[0]:.4f})')
        
        # # Set exact axis limits
        # plt.xlim(min(iterations), max(iterations))
        # plt.ylim(0.16, 0.36)  # Adjust upper limit based on your data
        
        # # Set y-axis ticks: 0.16, 0.18, 0.20, etc.
        # plt.yticks(np.arange(0.16, 0.36, 0.02))

        # plt.xlabel('Iteration', fontsize=12)
        # plt.ylabel('LPIPS', fontsize=12)
        # plt.title('Average LPIPS', fontsize=14)
        # plt.grid(True, alpha=0.3)
        # plt.legend(fontsize=12)
        # plt.tight_layout()
        # plt.savefig('lpips_average_from_csv.png', dpi=600, bbox_inches='tight')
        # print("Plot from CSV saved to: lpips_average_from_csv.png")
        # plt.show()
        
        # Minimum plot with same styling
        min_trend_coeffs = np.polyfit(iterations, min_distances, 1)
        min_trend_line = np.poly1d(min_trend_coeffs)
        
        plt.figure(figsize=(14, 8))
        plt.plot(iterations, min_distances, 'o-', linewidth=2, markersize=4, 
                color='steelblue', label='Minimum LPIPS', zorder=3)
        
        # For minimum plot, we don't have individual data points for SE/SD bands
        # So we'll just show the line and trend
        
        # Trend line (red dashed) 
        plt.plot(iterations, min_trend_line(iterations), '--', linewidth=2, 
                color='red', alpha=0.8, label=f'Linear Trend (slope={min_trend_coeffs[0]:.4f})')
        
        # Set exact axis limits for minimum plot
       
        # Calculate appropriate y-limits for minimum data
       # Calculate appropriate y-limits for minimum data
        plt.xlim(min(iterations), max(iterations))
        y_min = 0.0
        y_max = 1.0

        plt.ylim(y_min, y_max)
        plt.yticks(np.arange(y_min, y_max + 0.01, 0.2))  # Add small value to include 1.0
        plt.xlabel('Iteration', fontsize=12)
        plt.ylabel('LPIPS', fontsize=12)
        plt.title('Minimum LPIPS', fontsize=14)
        plt.grid(True, alpha=0.3)
        plt.legend(fontsize=12)
        plt.tight_layout()
        plt.savefig('lpips_minimum_from_csv.png', dpi=600, bbox_inches='tight')
        print("Minimum plot from CSV saved to: lpips_minimum_from_csv.png")
        plt.show()
        
        print(f"\n=== TREND ANALYSIS ===")
        print(f"Average LPIPS trend: slope = {trend_coeffs[0]:.6f}")
        print(f"Minimum LPIPS trend: slope = {min_trend_coeffs[0]:.6f}")
        
    except Exception as e:
        print(f"Error reading CSV: {e}")

def analyze_user_progression_from_results(user_task_results):
    """Analyze user progression across tasks using already collected data"""
    print("\n=== USER PROGRESSION ANALYSIS ===")
    
    if not user_task_results:
        print("No user task data available for progression analysis")
        return {}
    
    user_progression = {}
    
    for user, task_data in user_task_results.items():
        # Only analyze tasks 1-9
        tasks = sorted([t for t in task_data.keys() if 1 <= t <= 9])
        
        if len(tasks) < 3:  # Need at least 3 tasks
            continue
        
        # Calculate best score for each task
        task_best_scores = []
        for task in tasks:
            if task_data[task]:
                task_best_scores.append(min(task_data[task]))
        
        if len(task_best_scores) >= 3:
            # Calculate improvement (first task - last task)
            improvement = task_best_scores[0] - task_best_scores[-1]
            
            user_progression[user] = {
                'tasks': len(tasks),
                'first_score': task_best_scores[0],
                'last_score': task_best_scores[-1],
                'improvement': improvement,
                'status': 'IMPROVING' if improvement > 0.01 else 'DECLINING' if improvement < -0.01 else 'STABLE'
            }
    
    if not user_progression:
        print("No users found with sufficient data (need at least 3 tasks)")
        return {}
    
    # Print results
    improving = sum(1 for p in user_progression.values() if p['status'] == 'IMPROVING')
    declining = sum(1 for p in user_progression.values() if p['status'] == 'DECLINING')
    stable = len(user_progression) - improving - declining
    
    print(f"Analyzed {len(user_progression)} users:")
    print(f"  Improving: {improving} ({improving/len(user_progression)*100:.1f}%)")
    print(f"  Declining: {declining} ({declining/len(user_progression)*100:.1f}%)")
    print(f"  Stable: {stable} ({stable/len(user_progression)*100:.1f}%)")
    
    # Save progression results to CSV
    progression_csv = 'user_progression_summary.csv'
    with open(progression_csv, 'w', newline='') as f:
        import csv
        writer = csv.writer(f)
        writer.writerow(['User', 'Tasks_Completed', 'First_Best_LPIPS', 'Last_Best_LPIPS', 'Improvement', 'Status'])
        
        for user, data in user_progression.items():
            writer.writerow([
                user,
                data['tasks'],
                round(data['first_score'], 6),
                round(data['last_score'], 6),
                round(data['improvement'], 6),
                data['status']
            ])
    
    print(f"User progression results saved to: {progression_csv}")
    return user_progression

# Usage:
if __name__ == "__main__":
    results=lpips_av_min_std_analysis()
    #analyze_user_progression_from_results(results)
    plot_from_csv('lpips_avg_results.csv')