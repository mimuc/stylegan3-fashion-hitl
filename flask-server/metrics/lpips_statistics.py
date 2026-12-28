import lpips
import numpy as np
import re
import os 
import matplotlib.pyplot as plt
from collections import defaultdict
import csv
from PIL import Image
import torch
def analyze_lpips_statistics_from_csv(csv_file='lpips_avg_results.csv'):
    """Analyze statistics from existing CSV and identify best performers"""
    import pandas as pd
    import numpy as np
    
    try:
        # Read the existing CSV
        df = pd.read_csv(csv_file)
        
        iterations = df['Iteration'].values
        avg_distances = df['Avg_LPIPS'].values
        min_distances = df['Min_LPIPS'].values
        std_distances = df['Std_LPIPS'].values
        num_samples = df['Num_Samples'].values
        
        # Basic statistics
        overall_best_lpips = min(min_distances)
        best_iteration = iterations[np.argmin(min_distances)]
        overall_worst_lpips = max(avg_distances + std_distances)
        
        # Estimate how many values are below thresholds
        # This is approximate since we only have mean/std from CSV
        total_samples = sum(num_samples)
        
        # For each iteration, estimate count below threshold using normal distribution approximation
        def estimate_below_threshold(mean, std, n_samples, threshold):
            if std == 0:
                return n_samples if mean < threshold else 0
            # Using cumulative distribution function approximation
            from scipy.stats import norm
            prob_below = norm.cdf(threshold, mean, std)
            return int(prob_below * n_samples)
        
        # Count estimates for different thresholds
        thresholds = [0.10, 0.15, 0.20]
        threshold_stats = {}
        
        for threshold in thresholds:
            total_below = 0
            best_iter_count = 0
            best_iter = None
            
            for i, (iteration, mean, std, n) in enumerate(zip(iterations, avg_distances, std_distances, num_samples)):
                count_below = estimate_below_threshold(mean, std, n, threshold)
                total_below += count_below
                
                if count_below > best_iter_count:
                    best_iter_count = count_below
                    best_iter = iteration
            
            threshold_stats[threshold] = {
                'total_below': total_below,
                'percentage_below': round((total_below / total_samples) * 100, 2),
                'best_iteration': best_iter,
                'count_at_best_iteration': best_iter_count
            }
        
        # Calculate convergence statistics
        start_samples = num_samples[0]
        final_samples = num_samples[-1]
        retention_rate = (final_samples / start_samples) * 100
        
        # Find median convergence (where samples drop to 50% of original)
        median_convergence = None
        for i, samples in enumerate(num_samples):
            if samples <= start_samples * 0.5:
                median_convergence = iterations[i]
                break
        
        # Results summary
        results = {
            'best_lpips_achieved': round(overall_best_lpips, 6),
            'best_lpips_iteration': best_iteration,
            'worst_lpips_observed': round(overall_worst_lpips, 6),
            'median_avg_lpips': round(np.median(avg_distances), 6),
            'estimated_median_convergence_iteration': median_convergence,
            'total_images_analyzed': total_samples,
            'initial_images': start_samples,
            'final_images': final_samples,
            'retention_rate_percent': round(retention_rate, 1),
            'total_participants': 18
        }
        
        # Add threshold statistics
        for threshold in thresholds:
            prefix = f'below_{str(threshold).replace(".", "")}'
            results[f'{prefix}_estimated_count'] = threshold_stats[threshold]['total_below']
            results[f'{prefix}_estimated_percentage'] = threshold_stats[threshold]['percentage_below']
            results[f'{prefix}_best_iteration'] = threshold_stats[threshold]['best_iteration']
        
        # Save to CSV
        stats_csv = 'lpips_comprehensive_statistics.csv'
        with open(stats_csv, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Metric', 'Value'])
            for key, value in results.items():
                writer.writerow([key, value])
        
        # Print summary
        print(f"\n=== COMPREHENSIVE LPIPS STATISTICS ===")
        print(f"Total participants: 18")
        print(f"Total images analyzed: {total_samples}")
        print(f"Best LPIPS achieved: {overall_best_lpips:.6f} (at iteration {best_iteration})")
        print(f"Median average LPIPS: {results['median_avg_lpips']:.6f}")
        print(f"Estimated median convergence: iteration {median_convergence}")
        print(f"Retention rate: {retention_rate:.1f}% continued to final iteration")
        
        print(f"\n=== THRESHOLD ANALYSIS (ESTIMATED) ===")
        for threshold in thresholds:
            stats = threshold_stats[threshold]
            print(f"Below {threshold}: ~{stats['total_below']} images ({stats['percentage_below']}%)")
            print(f"  Best iteration for {threshold}: {stats['best_iteration']} (~{stats['count_at_best_iteration']} images)")
        
        print(f"\nComprehensive statistics saved to: {stats_csv}")
        
        # Identify best performer based on minimum LPIPS achieved
        print(f"\n=== BEST PERFORMER IDENTIFICATION ===")
        print(f"Best single result: LPIPS {overall_best_lpips:.6f} at iteration {best_iteration}")
        print(f"This represents the best-performing user/image combination")
        print(f"Note: To identify specific user, you'd need to re-run the full analysis")
        
        return results
        
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return None

# Usage:
if __name__ == "__main__":
    analyze_lpips_statistics_from_csv('lpips_avg_results.csv')