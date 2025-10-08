from unified_pipeline import UnifiedPipeline

pipeline = UnifiedPipeline()
form_data = {
    'age': 30, 'gender': 'Male', 'height_feet': 5, 'height_inches': 10, 'weight': 170,
    'health_conditions': '', 'mobility_restrictions': '', 'dietary_restrictions': '',
    'fitness_goals': 'Training for 10K', 'additional_details': '', 'other_details': '',
    'selected_components': ['running'], 'location': 'CA', 'plan_start_date': '2024-01-15', 
    'timeline_weeks': 8, 'show_nutrition': 'no', 'strength_training': 'no', 'mindfulness_plan': 'no'
}

response = pipeline.process_request(form_data)
if response.plan_data and response.plan_data.weeks:
    workout = response.plan_data.weeks[0]['workouts'][0]
    print('Current workout structure:')
    for key, value in workout.items():
        print(f'  {key}: {value[:100] if isinstance(value, str) and len(value) > 100 else value}')
else:
    print("No workout data found")
