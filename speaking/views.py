import json
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
from django.db.models import Avg
from .models import (
    Category, Topic, Question, Session, SessionResponse, Feedback, ModelAnswer
)
from .utils import (
    get_default_questions,
    generate_ai_feedback,
    create_placeholder_feedback,
)

logger = logging.getLogger(__name__)


def landing(request):
    """Bosh sahifa — Landing Page."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'landing.html')


@login_required
def dashboard(request):
    """Asosiy boshqaruv paneli."""
    user = request.user
    sessions = Session.objects.filter(user=user)

    # Oxirgi 5 ta natijaning o'rtacha bali
    recent_feedbacks = Feedback.objects.filter(
        session__user=user,
        session__status='done'
    ).order_by('-created_at')[:5]

    avg_band = recent_feedbacks.aggregate(avg=Avg('overall_band'))['avg'] or 0

    # Davom etayotgan sessiya
    in_progress = sessions.filter(status='in_progress').first()

    # Oxirgi 10 ta sessiya — grafik uchun
    chart_data = list(
        Feedback.objects.filter(session__user=user, session__status='done')
        .order_by('created_at')[:10]
        .values_list('overall_band', flat=True)
    )

    # Oxirgi sessiyalar ro'yxati
    recent_sessions = sessions.filter(status='done').select_related('feedback', 'topic')[:8]

    # Umumiy statistika
    total_sessions = sessions.filter(status='done').count()
    total_minutes = sum(
        (s.total_duration or 0) for s in sessions.filter(status='done')
    ) / 60

    context = {
        'avg_band': round(avg_band, 1),
        'in_progress': in_progress,
        'chart_data': json.dumps(chart_data),
        'recent_sessions': recent_sessions,
        'total_sessions': total_sessions,
        'total_minutes': round(total_minutes),
        'target_band': user.target_band,
    }
    return render(request, 'speaking/dashboard.html', context)


@login_required
def session_new(request):
    """Yangi sessiya — Part tanlash sahifasi."""
    return render(request, 'speaking/session_new.html')


@login_required
@transaction.atomic
def session_create(request):
    """Sessiya yaratish va birinchi part sahifasiga yo'naltirish."""
    if request.method == 'POST':
        session_type = request.POST.get('session_type', 'part1')

        # Yangi sessiya yaratish
        session = Session.objects.create(
            user=request.user,
            session_type=session_type,
            status='in_progress'
        )

        # Part raqamini aniqlash
        if session_type == 'full_mock':
            part_num = 1
        else:
            part_num = int(session_type.replace('part', ''))

        return redirect('session_part', id=session.id, part_num=part_num)

    return redirect('session_new')


@login_required
def session_part(request, id, part_num):
    """Part 1, 2 yoki 3 mashq sahifasi."""
    session = get_object_or_404(Session, id=id, user=request.user)

    # Part uchun savollarni tanlash
    questions = list(
        Question.objects.filter(part_type=part_num, is_active=True)
        .order_by('?')[:6 if part_num != 2 else 1]
    )

    if not questions:
        # Agar savollar yo'q bo'lsa, default savollar (utils.py dan)
        questions = get_default_questions(part_num)

    # Template tanlash
    template_map = {
        1: 'speaking/part1.html',
        2: 'speaking/part2.html',
        3: 'speaking/part3.html',
    }

    context = {
        'session': session,
        'questions': questions,
        'questions_json': json.dumps([{
            'id': q.id if hasattr(q, 'id') else 0,
            'text': q.text if hasattr(q, 'text') else q['text'],
            'hint': q.hint if hasattr(q, 'hint') else q.get('hint', ''),
        } for q in questions]),
        'part_num': part_num,
        'is_full_mock': session.session_type == 'full_mock',
    }

    return render(request, template_map.get(part_num, 'speaking/part1.html'), context)


@login_required
def session_transition(request, id, next_part):
    """Part o'rtasidagi o'tish ekrani (Full Mock uchun)."""
    session = get_object_or_404(Session, id=id, user=request.user)
    context = {
        'session': session,
        'next_part': next_part,
    }
    return render(request, 'speaking/transition.html', context)


@login_required
@require_POST
def session_upload(request, id):
    """Audio faylni yuklash (AJAX orqali)."""
    try:
        session = get_object_or_404(Session, id=id, user=request.user)

        audio_file = request.FILES.get('audio')
        question_id = request.POST.get('question_id')
        duration = request.POST.get('duration', 0)

        if audio_file:
            if audio_file.size > 50 * 1024 * 1024:  # 50 MB
                return JsonResponse({'status': 'error', 'message': 'Fayl hajmi juda katta (max 50MB)'}, status=400)

        if audio_file and question_id:
            with transaction.atomic():
                # Savolni tekshirish
                try:
                    if int(question_id) > 0:
                        question = Question.objects.get(id=question_id)
                    else:
                        raise ValueError("Invalid Question ID")
                except (Question.DoesNotExist, ValueError):
                    # Default savol qidirish yoki yaratish
                    topic = session.topic
                    if not topic:
                        topic = Topic.objects.first()
                    if not topic:
                        # Baza umuman bo'sh bo'lsa, avtomatik yaratamiz
                        import uuid
                        category, _ = Category.objects.get_or_create(
                            name="General",
                            defaults={'description': "General Category", 'slug': "general-category"}
                        )
                        topic, _ = Topic.objects.get_or_create(
                            category=category, 
                            title="Default Topic", 
                            defaults={'slug': f"default-topic-{uuid.uuid4().hex[:8]}"}
                        )
                    
                    q_text = request.POST.get('question_text', 'Savol')
                    part_val = int(request.POST.get('part_type', 1))

                    question, _ = Question.objects.get_or_create(
                        topic=topic,
                        text=q_text,
                        defaults={'part_type': part_val}
                    )

                # O'zgarishdan avval float qilishdagi xatolikni tutish
                try:
                    duration_val = float(duration) if duration else 0.0
                except ValueError:
                    duration_val = 0.0

                transcript_text = request.POST.get('transcript', '').strip()

                response = SessionResponse.objects.create(
                    session=session,
                    question=question,
                    audio_file=audio_file,
                    duration_seconds=duration_val,
                    transcript=transcript_text,
                )

            return JsonResponse({
                'status': 'success',
                'response_id': response.id,
            })

        return JsonResponse({'status': 'error', 'message': 'Audio fayl yoki savol topilmadi'}, status=400)
    except Exception as e:
        logger.error(f"Backend xatosi (session_upload): {str(e)}", exc_info=True)
        return JsonResponse({'error': 'Ichki server xatosi yuz berdi. Keyinroq qayta urinib ko\'ring.'}, status=500)


@login_required
def session_complete(request, id):
    """Sessiyani yakunlash va feedback sahifasiga yo'naltirish."""
    session = get_object_or_404(Session, id=id, user=request.user)
    session.mark_completed()

    # AI Feedback yaratish (utils.py dan)
    if not hasattr(session, 'feedback'):
        generate_ai_feedback(session)

    session.status = 'done'
    session.save()

    return redirect('session_feedback', id=session.id)


@login_required
def session_feedback(request, id):
    """Natija va Feedback sahifasi."""
    session = get_object_or_404(Session, id=id, user=request.user)

    feedback = getattr(session, 'feedback', None)
    responses = session.responses.select_related('question').all()

    context = {
        'session': session,
        'feedback': feedback,
        'responses': responses,
    }
    return render(request, 'speaking/feedback.html', context)


@login_required
def history(request):
    """Tarix — avvalgi sessiyalar ro'yxati."""
    sessions = Session.objects.filter(
        user=request.user,
        status='done'
    ).select_related('feedback', 'topic').prefetch_related('responses', 'responses__question')

    # Filtr
    part_filter = request.GET.get('part', '')
    if part_filter:
        sessions = sessions.filter(session_type=part_filter)

    context = {
        'sessions': sessions,
        'part_filter': part_filter,
    }
    return render(request, 'speaking/history.html', context)


@login_required
def model_answers(request):
    """Namunaviy javoblar sahifasi."""
    answers = ModelAnswer.objects.select_related('question', 'question__topic').all()

    part_filter = request.GET.get('part', '')
    if part_filter:
        answers = answers.filter(question__part_type=int(part_filter))

    context = {
        'answers': answers,
        'part_filter': part_filter,
    }
    return render(request, 'speaking/model_answers.html', context)


# ========== Yordamchi funksiyalar utils.py ga ko'chirildi ==========
# get_default_questions, generate_ai_feedback, create_placeholder_feedback
# — barchasi speaking/utils.py da
