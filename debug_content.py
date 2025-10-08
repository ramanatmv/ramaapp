#!/usr/bin/env python3
from unified_pipeline import UnifiedPipeline

form_data = {
    'fitness_level': 'beginner',
    'main_goal': '5k',
    'weekly_schedule': '3-4 days',
    'limitations': '',
    'gear': 'basic',
    'experience': '0-6 months',
    'current_volume': '0-10 miles'
}

print('🧪 Testing training plan content details...')
try:
    pipeline = UnifiedPipeline()
    result = pipeline.process_request(form_data)
    print('✅ Success! Plan generated')
    print('Response type:', result.response_type)
    print()
    
    # Check the actual content
    print('=== ACTUAL CONTENT ===')
    print('Content length:', len(result.content) if result.content else 0)
    if result.content:
        print('Content preview:')
        print(result.content[:1000] + '...' if len(result.content) > 1000 else result.content)
    
    print()
    print('=== PLAN DATA ===')
    if hasattr(result, 'plan_data') and result.plan_data:
        print('Plan data exists:', True)
        print('Plan weeks:', len(result.plan_data.weeks) if result.plan_data.weeks else 0)
        print('Overall guidance:', result.plan_data.overall_guidance[:200] + '...' if result.plan_data.overall_guidance else 'None')
        
        if result.plan_data.weeks and len(result.plan_data.weeks) > 0:
            print()
            print('=== WEEK 1 DETAILS ===')
            week1 = result.plan_data.weeks[0]
            print('Week 1 keys:', list(week1.keys()) if isinstance(week1, dict) else 'Not a dict')
            if isinstance(week1, dict):
                print('Week number:', week1.get('week_number'))
                print('Total mileage:', week1.get('total_mileage'))
                print('Focus:', week1.get('focus'))
                workouts = week1.get('workouts', [])
                print('Number of workouts:', len(workouts))
                if workouts:
                    print('First workout:', workouts[0])
    else:
        print('No plan data found')
        
    print()
    print('=== WELLNESS DATA ===')
    if hasattr(result, 'wellness_data') and result.wellness_data:
        print('Wellness data exists:', True)
        wellness_attrs = [attr for attr in dir(result.wellness_data) if not attr.startswith('_')]
        print('Wellness attributes:', wellness_attrs)
    else:
        print('No wellness data found')
        
    print()
    print('=== RESPONSE OBJECT INSPECTION ===')
    result_attrs = [attr for attr in dir(result) if not attr.startswith('_')]
    print('Result attributes:', result_attrs)
        
except Exception as e:
    print('❌ Failed:', str(e))
    import traceback
    traceback.print_exc()
