import pandas as pd
import numpy as np

# Set random seed for reproducibility
np.random.seed(42)

# Number of samples
n_samples = 1000

# Generating data
data = {
    'plot_area': np.random.randint(800, 5001, n_samples),
    'number_of_floors': np.random.randint(1, 4, n_samples),
    'number_of_rooms': np.random.randint(2, 7, n_samples),
    'finish_quality': np.random.choice(['Basic', 'Standard', 'Premium', 'Luxury'], n_samples),
    'site_conditions': np.random.choice(['Flat', 'Sloped'], n_samples),
    'material_type': np.random.choice(['Brick', 'Concrete', 'Wood'], n_samples)
}

df = pd.DataFrame(data)

# Cost Calculation Logic
def calculate_cost(row):
    base_rate = np.random.randint(1200, 2001)
    base_cost = row['plot_area'] * base_rate
    
    # Floor adjustment (Extra 20% per additional floor above 1)
    floor_multiplier = 1 + (0.2 * (row['number_of_floors'] - 1))
    
    # Quality adjustment
    quality_multipliers = {
        'Basic': 1.0,
        'Standard': 1.0, # Assuming Standard is baseline 
        'Premium': 1.3,
        'Luxury': 1.6
    }
    quality_multiplier = quality_multipliers.get(row['finish_quality'], 1.0)
    
    # Site condition adjustment
    site_multiplier = 1.1 if row['site_conditions'] == 'Sloped' else 1.0
    
    # Material adjustment (Not specified in multiplier logic but good for noise/variance)
    # Adding slight variance for material type to make it realistic 
    # (e.g., Wood might be slightly more expensive than Brick)
    material_variance = 1.0
    if row['material_type'] == 'Wood':
        material_variance = 1.05
    elif row['material_type'] == 'Concrete':
        material_variance = 1.02
        
    total_cost = base_cost * floor_multiplier * quality_multiplier * site_multiplier * material_variance
    return int(total_cost)

df['total_cost'] = df.apply(calculate_cost, axis=1)

# Save dataset
output_file = 'ml/construction_dataset.csv'
df.to_csv(output_file, index=False)

print(f"Dataset saved to {output_file}")
print(f"Shape: {df.shape}")
print("\nFirst 5 rows:")
print(df.head())
