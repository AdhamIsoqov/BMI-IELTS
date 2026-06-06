import os
import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


def question_audio_path(instance, filename):
    """Savollarning audiolari uchun tartiblangan papka"""
    return f"speaking_data/questions/part_{instance.part_type}/topic_{instance.topic.id}/{filename}"

def session_audio_path(instance, filename):
    """Foydalanuvchi sessiya javoblari uchun tartiblangan papka"""
    return f"speaking_data/users/user_{instance.session.user.id}/session_{instance.session.id}/part_{instance.question.part_type}/{filename}"

class Category(models.Model):
    """Mavzu toifasi (masalan, Daily Life, Travel, Technology)."""
    name = models.CharField(max_length=100, verbose_name='Nomi')
    slug = models.SlugField(unique=True)
    icon = models.CharField(max_length=50, blank=True, help_text='Emoji yoki icon nomi')
    description = models.TextField(blank=True, verbose_name='Tavsif')
    order = models.IntegerField(default=0, verbose_name='Tartib')

    class Meta:
        verbose_name = 'Kategoriya'
        verbose_name_plural = 'Kategoriyalar'
        ordering = ['order', 'name']

    def __str__(self):
        return self.name


class Topic(models.Model):
    """IELTS Speaking mavzusi."""
    DIFFICULTY_CHOICES = [
        ('easy', 'Oson'),
        ('medium', 'O\'rta'),
        ('hard', 'Qiyin'),
    ]

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='topics')
    title = models.CharField(max_length=200, verbose_name='Sarlavha')
    slug = models.SlugField(unique=True)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Mavzu'
        verbose_name_plural = 'Mavzular'
        ordering = ['category', 'title']

    def __str__(self):
        return self.title


class Question(models.Model):
    """Savol — Part 1, 2 yoki 3 uchun."""
    PART_CHOICES = [
        (1, 'Part 1 — Interview'),
        (2, 'Part 2 — Cue Card'),
        (3, 'Part 3 — Discussion'),
    ]

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField(verbose_name='Savol matni')
    hint = models.TextField(blank=True, verbose_name='Maslahat', help_text='Cue card sub-savollar yoki hint')
    audio_file = models.FileField(upload_to=question_audio_path, blank=True, null=True, verbose_name='Savol audiosi (ixtiyoriy)')
    part_type = models.IntegerField(choices=PART_CHOICES, default=1)
    order = models.IntegerField(default=0, verbose_name='Tartib')
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Savol'
        verbose_name_plural = 'Savollar'
        ordering = ['part_type', 'order']

    def __str__(self):
        return f"Part {self.part_type}: {self.text[:60]}"


class Session(models.Model):
    """Mashq sessiyasi — bir martalik mashq oqimi."""
    SESSION_TYPE_CHOICES = [
        ('part1', 'Part 1 — Interview'),
        ('part2', 'Part 2 — Cue Card'),
        ('part3', 'Part 3 — Discussion'),
        ('full_mock', 'Full Mock Test'),
    ]

    STATUS_CHOICES = [
        ('in_progress', 'Jarayonda'),
        ('completed', 'Yakunlangan'),
        ('analyzing', 'Tahlil qilinmoqda'),
        ('done', 'Tayyor'),
        ('failed', 'Xatolik'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sessions')
    session_type = models.CharField(max_length=20, choices=SESSION_TYPE_CHOICES)
    topic = models.ForeignKey(Topic, on_delete=models.SET_NULL, null=True, blank=True, related_name='sessions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')
    current_part = models.IntegerField(default=1, help_text='Hozirgi part raqami (full_mock uchun)')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    total_duration = models.FloatField(null=True, blank=True, help_text='Umumiy davomiylik (soniya)')

    class Meta:
        verbose_name = 'Sessiya'
        verbose_name_plural = 'Sessiyalar'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} — {self.get_session_type_display()} ({self.created_at.strftime('%d.%m.%Y')})"

    def mark_completed(self):
        self.status = 'completed'
        self.completed_at = timezone.now()
        if self.created_at:
            self.total_duration = (self.completed_at - self.created_at).total_seconds()
        self.save()


class SessionResponse(models.Model):
    """Sessiya ichidagi har bir savolga berilgan javob."""
    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='responses')
    audio_file = models.FileField(upload_to=session_audio_path, blank=True, null=True)
    transcript = models.TextField(blank=True, verbose_name='Matn')
    duration_seconds = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Javob'
        verbose_name_plural = 'Javoblar'
        ordering = ['created_at']

    def __str__(self):
        return f"Javob: {self.question.text[:40]}"


class Feedback(models.Model):
    """AI tomonidan generatsiya qilingan feedback — sessiya uchun."""
    session = models.OneToOneField(Session, on_delete=models.CASCADE, related_name='feedback')

    # IELTS Speaking band score kriteriyalari
    overall_band = models.FloatField(default=0, verbose_name='Umumiy band')
    fluency_coherence = models.FloatField(default=0, verbose_name='Fluency & Coherence')
    lexical_resource = models.FloatField(default=0, verbose_name='Lexical Resource')
    grammatical_range = models.FloatField(default=0, verbose_name='Grammatical Range & Accuracy')
    pronunciation = models.FloatField(default=0, verbose_name='Pronunciation')

    # Batafsil izohlar
    fluency_comment = models.TextField(blank=True, verbose_name='Fluency izohi')
    lexical_comment = models.TextField(blank=True, verbose_name='Lexical izohi')
    grammar_comment = models.TextField(blank=True, verbose_name='Grammar izohi')
    pronunciation_comment = models.TextField(blank=True, verbose_name='Pronunciation izohi')
    general_advice = models.TextField(blank=True, verbose_name='Umumiy maslahat')

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Feedback'
        verbose_name_plural = 'Feedbacklar'

    def __str__(self):
        return f"Feedback: {self.session} — Band {self.overall_band}"


class ModelAnswer(models.Model):
    """Namunaviy javoblar — Part 1/2/3 uchun."""
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='model_answers')
    text = models.TextField(verbose_name='Javob matni')
    audio_file = models.FileField(upload_to='model_audios/', blank=True, null=True)
    band_score = models.FloatField(default=7.0, verbose_name='Band score')
    notes = models.TextField(blank=True, verbose_name='Izoh', help_text='Nima uchun bu javob yaxshi')

    class Meta:
        verbose_name = 'Namunaviy javob'
        verbose_name_plural = 'Namunaviy javoblar'

    def __str__(self):
        return f"Model javob: {self.question.text[:40]} — Band {self.band_score}"
