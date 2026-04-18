from django.core.management.base import BaseCommand
from apps.search.models import Review


class Command(BaseCommand):
    help = 'Delete all reviews — run before going live to clear seed data. Officers are untouched.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--confirm',
            action='store_true',
            help='Required flag — must be passed explicitly to prevent accidental runs.',
        )

    def handle(self, *args, **options):
        if not options['confirm']:
            self.stdout.write(self.style.ERROR(
                'Safety check: pass --confirm to actually delete reviews.\n'
                '  python manage.py clear_reviews --confirm'
            ))
            return

        count, _ = Review.objects.all().delete()
        self.stdout.write(self.style.SUCCESS(
            f'Deleted {count} review(s). Officers and all other data are untouched.'
        ))
