"""
speaking/forms.py — SpeakPro Speaking app formlari
"""

from django import forms


class SessionTypeForm(forms.Form):
    """Yangi sessiya uchun part tanlash formasi."""
    SESSION_TYPE_CHOICES = [
        ('part1',     'Part 1 — Interview (4–5 daqiqa)'),
        ('part2',     'Part 2 — Cue Card (3–4 daqiqa)'),
        ('part3',     'Part 3 — Discussion (4–5 daqiqa)'),
        ('full_mock', 'Full Mock Test (11–14 daqiqa)'),
    ]

    session_type = forms.ChoiceField(
        choices=SESSION_TYPE_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'visually-hidden'}),
        initial='part1',
        label='Sessiya turi',
    )


class FeedbackFilterForm(forms.Form):
    """Tarix sahifasidagi filtr formasi."""
    PART_CHOICES = [
        ('',          'Barchasi'),
        ('part1',     'Part 1'),
        ('part2',     'Part 2'),
        ('part3',     'Part 3'),
        ('full_mock', 'Full Mock'),
    ]

    BAND_CHOICES = [
        ('', 'Har qanday ball'),
        ('5', '5 va undan past'),
        ('6', '6+'),
        ('7', '7+'),
        ('8', '8+'),
    ]

    part   = forms.ChoiceField(
        choices=PART_CHOICES,
        required=False,
        label='Part turi',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
    )
    band   = forms.ChoiceField(
        choices=BAND_CHOICES,
        required=False,
        label='Band score',
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'}),
    )
