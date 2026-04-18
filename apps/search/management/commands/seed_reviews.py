import random
import time
from django.core.management.base import BaseCommand
from django.db.models import Avg
from apps.search.models import Officer, Review

# Reviews bucketed by sentiment tier, matched to rating ranges
# Low (1-3): concerning interactions, potential bias, lack of professionalism
# Mid (4-6): neutral, mixed, unremarkable
# High (7-10): professional, de-escalating, community-positive

LOW_REVIEWS = [
    (
        "Stopped without clear reason near Englewood",
        "I was walking home from work and was stopped and asked to identify myself. When I asked why I was being stopped, the officer did not give a clear answer. The interaction felt targeted and I did not feel I had done anything to warrant the stop. I was eventually let go but the experience was unsettling.",
    ),
    (
        "Dismissive response to a harassment report",
        "I called to report ongoing harassment from a neighbor. The officer who responded seemed uninterested in taking a full statement and left within ten minutes without documenting the details I provided. I followed up with the district and was told no report had been filed.",
    ),
    (
        "Traffic stop felt racially motivated",
        "I was pulled over in a neighborhood I do not typically drive through. The officer offered no clear explanation for the stop beyond saying I looked suspicious. My vehicle registration was current and I had no violations. The stop lasted over 30 minutes. I have filed a formal inquiry with the department.",
    ),
    (
        "Aggressive tone during a welfare check",
        "Officers responded to a wellness check I requested for a family member who was in mental health crisis. Rather than attempting to de-escalate, the officer raised his voice and made the situation more volatile. My family member was ultimately transported, but the approach was unnecessarily confrontational for the circumstances.",
    ),
    (
        "Unresponsive to a reported break-in",
        "I called to report a break-in at my vehicle. The officer arrived over two hours later, took a brief look, and declined to file a report saying there was not enough evidence. I asked for a report number for my insurance claim and was told to call the district directly. Poor follow-through.",
    ),
    (
        "Officer did not identify himself when asked",
        "During a stop near the transit station, I asked the officer for his badge number and name as is my right. He did not provide it clearly and became visibly agitated. The interaction did not result in any citation but left me feeling that my request for basic transparency was unwelcome.",
    ),
    (
        "Foot patrol — unfriendly to residents",
        "Multiple neighbors on our block have noted that this officer is generally unfriendly during foot patrols and has made comments that residents found condescending. We understand enforcement is part of the job but the manner in which this officer engages with residents on the South Side does not match the community policing standards the district has publicly committed to.",
    ),
    (
        "Excessive delay responding to an assault report",
        "I called 911 after witnessing an assault. Officers arrived 45 minutes later. By that point the individuals involved had left the area. When I described what I saw, the officer cut me off several times and appeared to be rushing through the report. This did not feel like an adequate response.",
    ),
]

MID_REVIEWS = [
    (
        "Routine traffic stop, no major issues",
        "Was pulled over for running a yellow light near Pilsen. The officer was not particularly warm but was professional. Issued a ticket and explained how to contest it if I chose to. Interaction was about eight minutes.",
    ),
    (
        "Called for a noise complaint — resolved eventually",
        "Took about 40 minutes to arrive for a noise complaint on a weekend night. Situation was resolved but the wait was long. Officer was polite when they did arrive.",
    ),
    (
        "Stop and ID at the bus stop",
        "Was asked to show ID while waiting at the bus stop. Officer said there had been reports of theft in the area. I complied. The interaction was brief and nothing further happened, though I was not entirely clear on the basis for the stop.",
    ),
    (
        "Vehicle accident report — average experience",
        "Officer responded to a minor fender bender I was involved in. Took the report and gave both parties a case number. Communication was minimal but sufficient. No complaints, but no standout professionalism either.",
    ),
    (
        "Patrol presence at a neighborhood meeting",
        "Officer attended a community meeting at the request of the alderman's office. Answered some questions but deferred most policy questions to the district commander. Presence was appreciated even if the engagement was limited.",
    ),
    (
        "Responded to suspicious activity report",
        "I called about a vehicle that had been idling outside my home for several hours. Officer arrived, checked on the vehicle, and said nothing was actionable. Did not elaborate much. Issue did resolve itself later that evening.",
    ),
    (
        "Parking enforcement interaction",
        "Received a ticket I believed was issued in error. Approached the officer to ask about the signage. He explained the regulation and pointed me to the appeals process. Interaction was neutral — neither warm nor difficult.",
    ),
    (
        "Responded to a disturbance near the school",
        "Officers were called to manage a disturbance after school hours near a middle school. They arrived promptly. The situation was diffused without incident but the approach was more forceful than probably necessary given it involved minors.",
    ),
]

HIGH_REVIEWS = [
    (
        "Handled a mental health crisis with care",
        "Officers responded to a call involving a family member experiencing a mental health episode. I was impressed by how calmly and patiently the lead officer spoke with my family member. He never raised his voice, made space, and waited until paramedics arrived. This is exactly the kind of response this community needs.",
    ),
    (
        "Went above and beyond after a break-in",
        "After my apartment was broken into, the responding officer spent nearly an hour documenting everything thoroughly. She gave me her direct contact and followed up two days later with an update on the case status. I rarely feel like the system works for residents in my neighborhood, but this interaction was an exception.",
    ),
    (
        "Traffic stop was respectful and efficient",
        "I was stopped for a broken tail light. The officer pointed it out, explained the safety risk, and sent me off with a verbal warning and a printout of repair shops nearby. The entire stop took under five minutes. Professional and straightforward.",
    ),
    (
        "Community event presence was genuinely engaging",
        "This officer attended our block club's summer event and spent time actually talking with residents — not just standing on the perimeter. He remembered names from a previous event and followed up on a concern a neighbor had raised months ago. That kind of continuity matters.",
    ),
    (
        "De-escalated a tense situation on my block",
        "There was a heated argument between neighbors that was getting loud. When the officer arrived he was calm, separated the parties, and listened to both sides without taking a position. By the time he left both neighbors had agreed to talk to the building manager. He prevented what could have been a much worse situation.",
    ),
    (
        "Helped a resident navigate the report process",
        "My elderly mother was a victim of a phone scam and was confused about how to file a report. The officer who responded was patient, explained the process step by step, and made sure she understood before leaving. He also left a card and told her to call if she had follow-up questions.",
    ),
    (
        "First on scene at a medical emergency",
        "Officer arrived before the ambulance and provided assistance until paramedics got there. Stayed calm throughout, kept bystanders at a reasonable distance, and briefed the paramedics thoroughly when they arrived. His presence made a genuinely difficult situation more manageable.",
    ),
    (
        "Consistent and fair foot patrol",
        "This officer has been a regular presence in our neighborhood for over a year. He is consistent, greets residents, and handles minor issues without escalating them. Several neighbors have specifically noted his approach as a model of what community policing should look like.",
    ),
    (
        "Responsive to a juvenile disturbance",
        "A group of teenagers were blocking the entrance to our building and getting confrontational when asked to move. The officer arrived quickly, spoke to the group respectfully, and resolved the situation without making arrests or threats. A proportionate and professional response.",
    ),
]

# Map rating ranges to their review pools
RATING_BUCKETS = [
    (range(1, 4),  LOW_REVIEWS),   # ratings 1–3
    (range(4, 7),  MID_REVIEWS),   # ratings 4–6
    (range(7, 11), HIGH_REVIEWS),  # ratings 7–10
]

# Weighted distribution across all ratings
RATINGS      = list(range(1, 11))
RATING_WEIGHTS = [4, 5, 6, 9, 11, 13, 16, 16, 12, 8]


def _pick_review(rating):
    for rng, pool in RATING_BUCKETS:
        if rating in rng:
            return random.choice(pool)
    return random.choice(MID_REVIEWS)


class Command(BaseCommand):
    help = 'Seed rating-consistent reviews across officer profiles and benchmark avg calculation'

    def add_arguments(self, parser):
        parser.add_argument('--count', type=int, default=250,
                            help='Number of reviews to create (default: 250)')
        parser.add_argument('--clear', action='store_true',
                            help='Delete all existing reviews before seeding')

    def handle(self, *args, **options):
        count = options['count']
        officer_ids = list(Officer.objects.values_list('id', flat=True))

        if not officer_ids:
            self.stdout.write(self.style.ERROR('No officers in database. Run populate first.'))
            return

        if options['clear']:
            deleted, _ = Review.objects.all().delete()
            self.stdout.write(self.style.WARNING(f'Cleared {deleted} existing reviews.'))

        # Concentrate reviews on a subset so the rated page fills up meaningfully
        target_ids = random.sample(officer_ids, min(60, len(officer_ids)))

        self.stdout.write(f'Seeding {count} reviews across {len(target_ids)} officers…')

        reviews = []
        for _ in range(count):
            rating = random.choices(population=RATINGS, weights=RATING_WEIGHTS, k=1)[0]
            title, text = _pick_review(rating)
            reviews.append(Review(
                title=title,
                text=text,
                rating=rating,
                officer_id=random.choice(target_ids),
            ))

        Review.objects.bulk_create(reviews)
        self.stdout.write(self.style.SUCCESS(f'Created {count} reviews.'))
        self._benchmark()

    def _benchmark(self):
        self.stdout.write('\n── Avg Rating Benchmark ──────────────────────────────')
        reviewed_ids = list(
            Officer.objects.filter(reviews__isnull=False)
            .values_list('id', flat=True)
            .distinct()
        )
        if not reviewed_ids:
            return

        sample = random.sample(reviewed_ids, min(10, len(reviewed_ids)))
        times = []
        for oid in sample:
            t0  = time.perf_counter()
            avg = Review.objects.filter(officer_id=oid).aggregate(avg=Avg('rating'))['avg']
            t1  = time.perf_counter()
            ms  = (t1 - t0) * 1000
            times.append(ms)
            count = Review.objects.filter(officer_id=oid).count()
            self.stdout.write(f'  Officer {oid:>6} | {count:>3} reviews | avg={avg:.1f}/10 | {ms:.2f}ms')

        self.stdout.write(f'\n  Mean: {sum(times)/len(times):.2f}ms — SQL AVG(), O(1) Python overhead.')
        self.stdout.write('──────────────────────────────────────────────────────\n')
