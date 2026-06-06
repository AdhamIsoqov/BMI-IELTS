from django.contrib import admin
from .models import Category, Topic, Question, Session, SessionResponse, Feedback, ModelAnswer


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon', 'order')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'difficulty', 'created_at')
    list_filter = ('category', 'difficulty')
    prepopulated_fields = {'slug': ('title',)}
    search_fields = ('title',)


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('text_short', 'topic', 'part_type', 'order', 'is_active')
    list_filter = ('part_type', 'is_active', 'topic__category')
    search_fields = ('text',)

    def text_short(self, obj):
        return obj.text[:80]
    text_short.short_description = 'Savol'


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ('user', 'session_type', 'status', 'created_at', 'total_duration')
    list_filter = ('session_type', 'status')
    search_fields = ('user__email', 'user__username')
    readonly_fields = ('created_at', 'completed_at')


@admin.register(SessionResponse)
class SessionResponseAdmin(admin.ModelAdmin):
    list_display = ('session', 'question_short', 'duration_seconds', 'created_at')
    list_filter = ('session__session_type',)

    def question_short(self, obj):
        return obj.question.text[:60]
    question_short.short_description = 'Savol'


@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('session', 'overall_band', 'fluency_coherence', 'lexical_resource',
                    'grammatical_range', 'pronunciation', 'created_at')
    list_filter = ('overall_band',)


@admin.register(ModelAnswer)
class ModelAnswerAdmin(admin.ModelAdmin):
    list_display = ('question_short', 'band_score')
    list_filter = ('band_score',)

    def question_short(self, obj):
        return obj.question.text[:60]
    question_short.short_description = 'Savol'
