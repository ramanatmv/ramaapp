from unified_pipeline import UnifiedPipeline
import json

# Test with simple form data
form_data = {
    'age': 30, 'gender': 'Male', 'height_feet': 5, 'height_inches': 10, 'weight': 170,
    'health_conditions': '', 'mobility_restrictions': '', 'dietary_restrictions': '',
    'fitness_goals': 'I want to train for a 10K race. Currently running about 15 miles per week.',
    'additional_details': 'Looking to improve my pace and endurance.',
    'other_details': 'Available to run 4 days per week',
    'selected_components': ['training_plan'], 'location': 'California',
    'plan_start_date': '2024-01-15', 'timeline_weeks': 8
}

pipeline = UnifiedPipeline()
response = pipeline.process_request(form_data)

if response.plan_data and response.plan_data.weeks:
    week1 = response.plan_data.weeks[0]
    workout1 = week1['workouts'][0]
    print('Sample workout fields:')
    for key, value in workout1.items():
        print(f'  {key}: {value}')
else:
    print("No plan data found")
