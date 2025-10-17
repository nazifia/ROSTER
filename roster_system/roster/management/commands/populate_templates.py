from django.core.management.base import BaseCommand
from roster.models import Department, SchedulingTemplate
import json

class Command(BaseCommand):
    help = 'Populates the database with sample scheduling templates'

    def handle(self, *args, **options):
        # Get or create a default department
        dept, created = Department.objects.get_or_create(
            name='Pharmacy',
            defaults={'description': 'Pharmacy Department'}
        )

        # Sample templates
        templates = [
            {
                'name': 'Classic 3-2 Pattern',
                'description': 'Classic work pattern: 3 working days followed by 2 days off, repeating continuously.',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['M', 'M', 'M', 'O', 'O'],
                    'repeat': True
                }),
                'is_active': True
            },
            {
                'name': '4-1 Work Week',
                'description': '4 consecutive working days with 1 day off, suitable for extended hours coverage.',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['M', 'M', 'M', 'M', 'O'],
                    'repeat': True
                }),
                'is_active': True
            },
            {
                'name': 'Weekend Balanced',
                'description': 'Ensures weekend work is balanced with 2 consecutive days off (Saturday-Sunday pattern).',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['M', 'M', 'M', 'M', 'M', 'O', 'O'],
                    'repeat': True
                }),
                'is_active': True
            },
            {
                'name': '8-Hour Rotation',
                'description': 'Rotating 8-hour shifts covering morning, afternoon, evening, and night with adequate rest.',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['M', 'A', 'E', 'N', 'O', 'O'],
                    'repeat': True
                }),
                'is_active': True
            },
            {
                'name': '12-Hour Pattern',
                'description': '12-hour shift pattern with alternating morning and night shifts.',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['M', 'M', 'N', 'N', 'O', 'O'],
                    'repeat': True
                }),
                'is_active': True
            },
            {
                'name': 'Mixed Shift Flex',
                'description': 'Flexible mixed shift pattern with varied hours and regular breaks.',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['M', 'A', 'M', 'E', 'O', 'O'],
                    'repeat': True
                }),
                'is_active': True
            },
            {
                'name': 'Pharmacy Standard',
                'description': 'Standard pharmacy shift pattern focusing on morning and afternoon shifts.',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['M', 'M', 'A', 'A', 'O', 'O', 'O'],
                    'repeat': True
                }),
                'is_active': True
            },
            {
                'name': 'Hospital Coverage',
                'description': 'Complete 24/7 hospital coverage with rotating shifts.',
                'department': dept,
                'pattern': json.dumps({
                    'pattern': ['N', 'N', 'M', 'M', 'A', 'A', 'O'],
                    'repeat': True
                }),
                'is_active': True
            }
        ]

        created_count = 0
        for template_data in templates:
            # Check if template already exists
            if not SchedulingTemplate.objects.filter(name=template_data['name']).exists():
                SchedulingTemplate.objects.create(**template_data)
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created template: {template_data["name"]}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Template already exists: {template_data["name"]}')
                )

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} scheduling templates.')
        )
