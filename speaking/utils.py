"""
speaking/utils.py — AI Feedback va yordamchi funksiyalar
views.py dan ajratilgan, qayta ishlatiladigan modul.
"""

import json
import logging
import os
import tempfile

from django.conf import settings

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# 1. DEFAULT SAVOLLAR
# ─────────────────────────────────────────────

DEFAULT_QUESTIONS = {
    1: [
        {'text': 'What is your full name?',                          'hint': ''},
        {'text': 'Where are you from?',                              'hint': ''},
        {'text': 'Do you work or study?',                            'hint': ''},
        {'text': 'What do you enjoy doing in your free time?',       'hint': ''},
        {'text': 'Do you like reading books?',                       'hint': ''},
        {'text': 'How often do you use the internet?',               'hint': ''},
    ],
    2: [
        {
            'text': 'Describe a place you have visited that you particularly liked.',
            'hint': (
                'You should say:\n'
                '• where it is\n'
                '• when you went there\n'
                '• what you did there\n'
                'and explain why you liked it.'
            ),
        }
    ],
    3: [
        {'text': "Do you think tourism is good for a country's economy?",     'hint': ''},
        {'text': 'How has tourism changed in your country over the years?',   'hint': ''},
        {'text': 'What are the negative effects of tourism on the environment?', 'hint': ''},
        {'text': 'Do you think people will travel more or less in the future?',  'hint': ''},
    ],
}


def get_default_questions(part_num: int) -> list:
    """Bazada savollar bo'lmasa, default ro'yxat qaytaradi."""
    return DEFAULT_QUESTIONS.get(part_num, DEFAULT_QUESTIONS[1])


# ─────────────────────────────────────────────
# 2. PLACEHOLDER FEEDBACK
# ─────────────────────────────────────────────

def create_placeholder_feedback(session) -> None:
    """
    AI ulanganda xato yoki API key yo'q bo'lganda
    tasodifiy band score bilan placeholder feedback yaratadi.
    """
    import random
    from .models import Feedback

    base = random.uniform(5.5, 7.5)

    Feedback.objects.create(
        session=session,
        overall_band=round(base, 1),
        fluency_coherence=round(base + random.uniform(-0.5, 0.5), 1),
        lexical_resource=round(base + random.uniform(-0.5, 0.5), 1),
        grammatical_range=round(base + random.uniform(-0.5, 0.5), 1),
        pronunciation=round(base + random.uniform(-0.5, 0.5), 1),
        fluency_comment=(
            'Gapirish tezligi va izchilligini yaxshilang. '
            'Gaplar orasida kam to\'xtang.'
        ),
        lexical_comment=(
            'Lug\'at boyligini oshiring. '
            'Ko\'proq sinonimlar va iboralar ishlating.'
        ),
        grammar_comment=(
            'Murakkab gap tuzilmalarini mashq qiling. '
            'Conditional va passive formalarni ko\'proq ishlating.'
        ),
        pronunciation_comment=(
            'So\'zlarni aniq talaffuz qiling. '
            'Stress va intonatsiyaga e\'tibor bering.'
        ),
        general_advice=(
            'Har kuni kamida 10 daqiqa ingliz tilida gapiring. '
            'Podcast eshiting va yangi so\'zlarni yozib boring.'
        ),
    )


# ─────────────────────────────────────────────
# 3. GEMINI AI FEEDBACK
# ─────────────────────────────────────────────

FEEDBACK_PROMPT = """\
Siz professional IELTS ekzaminatorisiz.
Foydalanuvchi IELTS Speaking {part_type} bo'yicha javob berdi.
Audioni eshitib, uning TALAFFUZ (Pronunciation), RAVONLIK (Fluency),
GRAMMATIKA (Grammatical Range) va LUG'AT BOYLIGINI (Lexical Resource) baholang.

Faqatgina quyidagi JSON formatida qaytaring, boshqa hech qanday izoh qo'shmang:
{{
  "overall_band": 6.5,
  "fluency_coherence": 6.0,
  "lexical_resource": 6.5,
  "grammatical_range": 6.0,
  "pronunciation": 7.0,
  "fluency_comment": "Ravonlik bo'yicha tahlil (o'zbek tilida)...",
  "lexical_comment": "Lug'at boyligi bo'yicha tahlil (o'zbek tilida)...",
  "grammar_comment": "Grammatik tahlil (o'zbek tilida)...",
  "pronunciation_comment": "Talaffuz tahlili (o'zbek tilida)...",
  "general_advice": "Umumiy maslahat (o'zbek tilida)...",
  "transcripts": {{
    "1": "Sizning javobingiz: [matn].\\n\\nKamchiliklar: [xatolar va to'g'ri variant]",
    "2": "Sizning javobingiz: [matn].\\n\\nKamchiliklar: [xatolar va to'g'ri variant]"
  }}
}}
"""


def safe_float(val, default=5.0):
    try:
        return float(val)
    except (ValueError, TypeError):
        return default


def generate_ai_feedback(session) -> None:
    """
    DeepSeek va Gemini orqali IELTS feedback va transkripsiya generatsiya qiladi.
    DeepSeek API orqali baholaydi, audio transkripsiya uchun Gemini ishlatiladi.
    Agar xato bo'lsa placeholder feedback yaratadi.
    """
    from .models import Feedback

    # Feedback allaqachon mavjudmi?
    if Feedback.objects.filter(session=session).exists():
        return

    responses = session.responses.select_related('question').all()
    if not responses.exists():
        create_placeholder_feedback(session)
        return

    gemini_api_key = getattr(settings, 'GEMINI_API_KEY', '')
    deepseek_api_key = getattr(settings, 'DEEPSEEK_API_KEY', '')

    # 1. Transkripsiya qilish (Gemini orqali)
    if gemini_api_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=gemini_api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')

            for idx, resp in enumerate(responses):
                if not resp.transcript and resp.audio_file:
                    audio_path = resp.audio_file.path
                    if os.path.exists(audio_path):
                        g_file = None
                        tmp_path = None
                        try:
                            # pydub orqali wav formatga o'tkazish
                            try:
                                from pydub import AudioSegment
                                audio = AudioSegment.from_file(audio_path)
                                tmp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
                                audio.export(tmp_file.name, format='wav')
                                tmp_file.close()
                                tmp_path = tmp_file.name
                                g_file = genai.upload_file(tmp_path, mime_type='audio/wav')
                            except Exception as pe:
                                logger.warning(f"pydub/ffmpeg transkripsiya xatosi: {pe}, asl fayl yuborilmoqda")
                                g_file = genai.upload_file(audio_path)

                            prompt = (
                                "You are a precise speech-to-text transcriber. Transcribe the following IELTS speaking audio recording exactly as spoken, without any edits, additions, or corrections. Output only the transcription."
                            )
                            ai_response = model.generate_content([prompt, g_file])
                            resp.transcript = ai_response.text.strip()
                            resp.save(update_fields=['transcript'])
                        except Exception as te:
                            logger.error(f"Javob {idx+1} transkripsiya qilinishida xatolik: {te}")
                        finally:
                            if g_file:
                                try:
                                    genai.delete_file(g_file.name)
                                except Exception:
                                    pass
                            if tmp_path and os.path.exists(tmp_path):
                                try:
                                    os.remove(tmp_path)
                                except Exception:
                                    pass
        except Exception as ge:
            logger.error(f"Gemini transkripsiya jarayonida umumiy xatolik: {ge}")

    # 2. DeepSeek orqali baholash
    if deepseek_api_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=deepseek_api_key, base_url="https://api.deepseek.com")

            # Matn tayyorlash
            user_content = f"Sessiya turi: {session.get_session_type_display()}\n\n"
            for idx, resp in enumerate(responses):
                user_content += f"Savol {idx+1}: {resp.question.text}\n"
                user_content += f"Nomzod javobi: \"{resp.transcript or '[Javob berilmagan/Ovoz yozilmagan]'}\"\n\n"

            system_prompt = (
                "You are an IELTS Speaking Evaluation Engine. You receive a transcript of a candidate's spoken answers along with the questions. "
                "Your job is to evaluate the answers strictly based on the official IELTS Speaking band descriptors (public version).\n\n"
                "Evaluate each of the four criteria:\n"
                "1. Fluency and Coherence (FC)\n"
                "2. Lexical Resource (LR)\n"
                "3. Grammatical Range and Accuracy (GRA)\n"
                "4. Pronunciation (P) - assessed indirectly: by analyzing word stress patterns, intonation cues from punctuation, typical phoneme errors inferred from misspellings (if any), and overall clarity of expression as would be perceived by a native listener.\n\n"
                "Use the following band descriptors as a guide:\n"
                "- Band 9: speaks fluently with only rare repetition or self-correction; any hesitation is content-related; uses a full range of pronunciation features with precision; uses a wide vocabulary with very natural and sophisticated control; uses a full range of structures with full flexibility and accuracy.\n"
                "- Band 8: speaks fluently with only occasional repetition or self-correction; hesitation is usually content-related; develops topics coherently; uses a wide vocabulary resource, readily and flexibly; produces a majority of error-free sentences; uses a wide range of pronunciation features; occasional inaccuracies.\n"
                "- Band 7: speaks at length without noticeable effort; some hesitation, repetition and/or self-correction; uses a range of connectives and discourse markers; uses vocabulary resource flexibly; uses less common and idiomatic vocabulary with some awareness of style; produces frequent error-free sentences though some grammatical mistakes persist; shows all positive features of Band 6 and some of Band 8.\n"
                "- Band 6: is willing to speak at length, though may lose coherence at times; uses a range of connectives but not always appropriately; has a sufficient vocabulary for topics; makes errors when using less common vocabulary; uses a mix of simple and complex structures, but with limited flexibility; makes frequent mistakes with complex structures; pronunciation is generally clear; uses a limited range of features.\n"
                "- Band 5: usually maintains flow of speech but uses repetition, self-correction and/or slow speech; may over-use certain connectives or discourse markers; can talk about familiar topics but with limited flexibility; basic vocabulary is adequate but errors in word choice; produces basic sentence forms with some accuracy; uses only a limited range of pronunciation features.\n"
                "- Band 4: cannot respond without noticeable pauses; may speak slowly, with frequent repetition and self-correction; links basic sentences but with errors; limited vocabulary for simple topics; basic sentence forms are common but errors are frequent and may lead to misunderstanding; uses limited pronunciation features; speech is often unintelligible.\n"
                "- Band 3: speaks with long pauses; limited ability to link sentences; has limited vocabulary; attempts basic sentence forms but errors are predominant; pronunciation is heavily influenced by L1, causing frequent misunderstanding.\n"
                "- Band 2: only produces isolated words or short utterances; no coherence; very limited vocabulary; cannot produce basic sentence forms; pronunciation is very difficult to understand.\n"
                "- Band 1: no communication possible; no rateable language.\n"
                "- Band 0: did not attend / completely silent / transcript empty.\n\n"
                "You MUST provide all feedback and comments (comment and general_feedback fields) in UZBEK language.\n"
                "Be precise, evidence-based, and never inflate bands. Always refer to specific phrases or errors in the transcript when writing comments.\n\n"
                "You MUST respond with a valid JSON object only, without any extra text or markdown formatting. The JSON structure must be exactly:\n"
                "{\n"
                '  "overall_band": number,\n'
                '  "fluency_coherence": {\n'
                '    "band": number,\n'
                '    "comment": "Uzbek comment"\n'
                '  },\n'
                '  "lexical_resource": {\n'
                '    "band": number,\n'
                '    "comment": "Uzbek comment"\n'
                '  },\n'
                '  "grammatical_range_accuracy": {\n'
                '    "band": number,\n'
                '    "comment": "Uzbek comment"\n'
                '  },\n'
                '  "pronunciation": {\n'
                '    "band": number,\n'
                '    "comment": "Uzbek comment"\n'
                '  },\n'
                '  "general_feedback": "Uzbek comment"\n'
                "}"
            )

            completion = client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                response_format={"type": "json_object"},
                temperature=0.3
            )

            response_text = completion.choices[0].message.content.strip()
            # Ba'zida ```json bloklari bilan qaytarsa tozalaymiz
            if response_text.startswith("```"):
                response_text = response_text.replace("```json", "").replace("```", "").strip()

            data = json.loads(response_text)

            Feedback.objects.create(
                session=session,
                overall_band=safe_float(data.get('overall_band')),
                fluency_coherence=safe_float(data.get('fluency_coherence', {}).get('band')),
                lexical_resource=safe_float(data.get('lexical_resource', {}).get('band')),
                grammatical_range=safe_float(data.get('grammatical_range_accuracy', {}).get('band')),
                pronunciation=safe_float(data.get('pronunciation', {}).get('band')),
                fluency_comment=data.get('fluency_coherence', {}).get('comment', ''),
                lexical_comment=data.get('lexical_resource', {}).get('comment', ''),
                grammar_comment=data.get('grammatical_range_accuracy', {}).get('comment', ''),
                pronunciation_comment=data.get('pronunciation', {}).get('comment', ''),
                general_advice=data.get('general_feedback', ''),
            )
            return
        except Exception as de:
            logger.error(f"DeepSeek evaluation failed: {de}. Falling back to Gemini/Placeholder.")

    # 3. Gemini Fallback (Agar DeepSeek o'chirilgan bo'lsa yoki xatolik bersa)
    if gemini_api_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=gemini_api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')
            prompt = FEEDBACK_PROMPT.format(part_type=session.session_type)
            contents = [prompt]
            uploaded = []

            for idx, resp in enumerate(responses):
                if not resp.audio_file:
                    continue
                audio_path = resp.audio_file.path
                if not os.path.exists(audio_path):
                    continue

                try:
                    from pydub import AudioSegment
                    audio = AudioSegment.from_file(audio_path)
                    tmp_file = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
                    audio.export(tmp_file.name, format='wav')
                    tmp_file.close()
                    g_file = genai.upload_file(tmp_file.name, mime_type='audio/wav')
                    uploaded.append((g_file, tmp_file.name))
                except Exception as e:
                    logger.warning(f'pydub/ffmpeg xatosi, asl fayl yuborilmoqda: {e}')
                    g_file = genai.upload_file(audio_path)
                    uploaded.append((g_file, None))

                contents.append(f'Savol {idx + 1}: {resp.question.text}')
                contents.append(uploaded[-1][0])

            if not uploaded:
                create_placeholder_feedback(session)
                return

            ai_response = model.generate_content(contents)
            response_text = (
                ai_response.text
                .replace('```json', '')
                .replace('```', '')
                .strip()
            )
            data = json.loads(response_text)

            transcripts = data.get('transcripts', {})
            for idx, resp in enumerate(responses):
                key = str(idx + 1)
                if key in transcripts:
                    resp.transcript = transcripts[key]
                    resp.save(update_fields=['transcript'])

            Feedback.objects.create(
                session=session,
                overall_band=safe_float(data.get('overall_band')),
                fluency_coherence=safe_float(data.get('fluency_coherence')),
                lexical_resource=safe_float(data.get('lexical_resource')),
                grammatical_range=safe_float(data.get('grammatical_range')),
                pronunciation=safe_float(data.get('pronunciation')),
                fluency_comment=data.get('fluency_comment', ''),
                lexical_comment=data.get('lexical_comment', ''),
                grammar_comment=data.get('grammar_comment', ''),
                pronunciation_comment=data.get('pronunciation_comment', ''),
                general_advice=data.get('general_advice', ''),
            )
            
            # Tozalash
            for g_file, local_path in uploaded:
                try:
                    genai.delete_file(g_file.name)
                except Exception:
                    pass
                if local_path and os.path.exists(local_path):
                    try:
                        os.remove(local_path)
                    except Exception:
                        pass
            return
        except Exception as ge:
            logger.error(f"Gemini fallback ham muvaffaqiyatsiz bo'ldi: {ge}")

    # Agar hech biri ishlamasa placeholder feedback yaratadi
    create_placeholder_feedback(session)

