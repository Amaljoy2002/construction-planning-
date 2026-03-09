import os
import re

# Graceful degradation for ML components
try:
    import joblib
    import sklearn
    import pandas as pd
    ML_AVAILABLE = True
except ImportError as e:
    print(f"ML Warning: Failed to import ML libraries: {e}")
    ML_AVAILABLE = False
    joblib = None
    pd = None

# Logic to find the model path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, 'model.pkl')

_model = None

def load_model():
    """Loads the trained model from disk."""
    global _model
    
    if not ML_AVAILABLE:
        return None
        
    if _model is None:
        try:
            _model = joblib.load(MODEL_PATH)
        except Exception as e:
            print(f"Model loading error: {e}")
            return None
    return _model

def predict_construction_cost(input_data):
    """
    Predicts construction cost based on input data.
    
    Args:
        input_data (dict): Dictionary containing the following keys:
                           - plot_area (int/float)
                           - number_of_floors (int)
                           - number_of_rooms (int)
                           - finish_quality (str): Basic, Standard, Premium, Luxury
                           - site_conditions (str): Flat, Sloped
                           - material_type (str): Brick, Concrete, Wood
                           
    Returns:
        float: Predicted cost, or None if prediction fails.
    """
    model = load_model()
    if model is None or pd is None:
        return None

    # Create DataFrame from input
    try:
        df = pd.DataFrame([input_data])
    except Exception as e:
        print(f"Data conversion error: {e}")
        return None
    
    # Ensure columns match training data
    # The pipeline handles OneHotEncoding internally, so we just need to pass the raw features
    # expected columns: ['plot_area', 'number_of_floors', 'number_of_rooms', 
    #                    'finish_quality', 'site_conditions', 'material_type']
    
    try:
        prediction = model.predict(df)
        return float(prediction[0])
    except Exception as e:
        print(f"Prediction error: {e}")
        return None

def parse_plot_area(plot_size_str):
    """Parses plot size string (e.g., '30x40') to total area."""
    try:
        # Try to extract numbers separate by 'x' or '*' or just a number
        match = re.search(r'(\d+)\s*[xX*]\s*(\d+)', str(plot_size_str))
        if match:
            width = int(match.group(1))
            length = int(match.group(2))
            return width * length
        else:
            # Assuming user entered total sqft directly if no 'x' found
            return int(re.sub(r'\D', '', str(plot_size_str)))
    except (ValueError, AttributeError):
        return 0

def calculate_room_cost(bedrooms, bathrooms, kitchens, halls, finish_quality):
    """Calculates room-based cost."""
    base_rates = {
        'bedroom': 250000,
        'bathroom': 150000,
        'kitchen': 200000,
        'hall': 300000
    }
    
    quality_multipliers = {
        'Basic': 1.0,
        'Standard': 1.2,
        'Premium': 1.5,
        'Luxury': 2.0
    }
    
    multiplier = quality_multipliers.get(finish_quality, 1.2)
    
    total_base = (bedrooms * base_rates['bedroom'] +
                  bathrooms * base_rates['bathroom'] +
                  kitchens * base_rates['kitchen'] +
                  halls * base_rates['hall'])
                  
    return total_base * multiplier

def get_room_cost_details(bedrooms, bathrooms, kitchens, halls, finish_quality):
    """Returns detailed cost breakdown."""
    base_rates = {
        'bedroom': 250000,
        'bathroom': 150000,
        'kitchen': 200000,
        'hall': 300000
    }
    
    quality_multipliers = {
        'Basic': 1.0,
        'Standard': 1.2,
        'Premium': 1.5,
        'Luxury': 2.0
    }
    
    multiplier = quality_multipliers.get(finish_quality, 1.2)
    
    details = {
        'bedroom_unit_cost': base_rates['bedroom'] * multiplier,
        'bathroom_unit_cost': base_rates['bathroom'] * multiplier,
        'kitchen_unit_cost': base_rates['kitchen'] * multiplier,
        'hall_unit_cost': base_rates['hall'] * multiplier,
        'bedroom_total': (bedrooms * base_rates['bedroom']) * multiplier,
        'bathroom_total': (bathrooms * base_rates['bathroom']) * multiplier,
        'kitchen_total': (kitchens * base_rates['kitchen']) * multiplier,
        'hall_total': (halls * base_rates['hall']) * multiplier,
        'multiplier': multiplier,
        'counts': {
            'bedrooms': bedrooms,
            'bathrooms': bathrooms,
            'kitchens': kitchens,
            'halls': halls
        }
    }
    
    return details
