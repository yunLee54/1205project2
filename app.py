import difflib
import html
import random
import re

import streamlit as st

ss = st.session_state
SIZES = [5, 10, 15, 20]
KIND_LABEL = {
    "en2ko": "🔤 영어 → 뜻 고르기",
    "ko2en": "🔁 뜻 → 영어 고르기",
    "spell": "✍️ 철자 쓰기",
}
TABS = {
    "cards": "🃏 카드",
    "quiz": "📝 퀴즈",
    "writing": "✍️ 작문",
    "list": "📋 목록",
    "mine": "⭐ 내 단어",
}

# ───────── 기존 core 모듈이 있으면 사용, 없으면 내장 기본값 사용 ─────────
try:
    from core.content_words import POS_KO, level_words as _external_level_words
except ImportError:
    POS_KO = {
        "noun": "명사",
        "verb": "동사",
        "adj": "형용사",
        "adv": "부사",
    }
    _SAMPLE_WORDS = [
        {"no": 1, "w": "abandon", "pos": "verb", "k": "버리다, 포기하다", "ex": "They had to abandon the plan due to bad weather."},
        {"no": 2, "w": "benefit", "pos": "noun", "k": "이익, 혜택", "ex": "Regular exercise brings many health benefits."},
        {"no": 3, "w": "capable", "pos": "adj", "k": "유능한, ~할 수 있는", "ex": "She is capable of solving complex problems."},
        {"no": 4, "w": "declare", "pos": "verb", "k": "선언하다, 신고하다", "ex": "The committee declared the results officially."},
        {"no": 5, "w": "essential", "pos": "adj", "k": "필수적인, 본질적인", "ex": "Water is essential for all living things."},
        {"no": 6, "w": "frequent", "pos": "adj", "k": "빈번한, 자주 일어나는", "ex": "He makes frequent trips to Seoul for work."},
        {"no": 7, "w": "generate", "pos": "verb", "k": "생성하다, 만들어내다", "ex": "Solar panels generate clean electricity."},
        {"no": 8, "w": "hesitate", "pos": "verb", "k": "망설이다, 주저하다", "ex": "Do not hesitate to ask if you need help."},
        {"no": 9, "w": "improve", "pos": "verb", "k": "향상시키다, 개선되다", "ex": "Reading every day helps improve your vocabulary."},
        {"no": 10, "w": "journey", "pos": "noun", "k": "여행, 여정", "ex": "Their journey across the mountains took three days."},
        {"no": 11, "w": "maintain", "pos": "verb", "k": "유지하다, 정비하다", "ex": "It is important to maintain a balanced diet."},
        {"no": 12, "w": "obvious", "pos": "adj", "k": "명백한, 분명한", "ex": "The answer to the question was obvious."},
    ]

    def _external_level_words(level):
        return _SAMPLE_WORDS

try:
    from core.content_grammar import level_grammar as _external_level_grammar
except ImportError:
    _GRAMMAR_BY_LEVEL = {
        "basic": [
            {
                "id": "simple_present_past",
                "title": "단순현재 / 단순과거 시제 & 주어-동사 수 일치",
                "rule": "현재의 습관·사실은 동사원형(3인칭 단수는 -s/-es), 끝난 과거 사건은 과거형(-ed 또는 불규칙)을 사용하세요.",
                "pattern": "주어 + 동사(현재/과거) + 목적어/보어",
                "sample": "I {w} my old habit every morning.",
                "ko_guide": "'{k}' 뜻을 살려 일상이나 과거 일을 한 문장으로 써 보세요.",
                "keywords": ["i ", "he ", "she ", "they ", "we "],
            },
            {
                "id": "can_be_able_to",
                "title": "조동사 / be동사 + 형용사 표현",
                "rule": "상태나 능력을 말할 때 '주어 + be동사 + 형용사' 또는 '조동사 + 동사원형' 형태를 지키세요.",
                "pattern": "주어 + be/조동사 + 형용사(또는 동사원형)",
                "sample": "This point is very {w} in daily life.",
                "ko_guide": "'{k}' 단어를 넣어 상태나 가능성을 간단히 설명해 보세요.",
                "keywords": ["is ", "are ", "was ", "were ", "can "],
            },
        ],
        "intermediate": [
            {
                "id": "rel_clause_participle",
                "title": "관계사절 / 분사구문으로 정보 덧붙이기",
                "rule": "명사 뒤에서 who/which/that 절이나 -ing/-ed 분사로 부연 설명을 자연스럽게 이어 보세요.",
                "pattern": "명사 + (which/who/that + 절 또는 분사구) + 동사",
                "sample": "The plan that we {w} helped the whole team.",
                "ko_guide": "'{k}' 단어를 쓰고, 앞뒤 정보를 연결하는 절이나 구를 포함해 보세요.",
                "keywords": ["which ", "who ", "that ", "because ", "when "],
            },
            {
                "id": "infinitive_gerund",
                "title": "동명사(주어/목적어) & to부정사 활용",
                "rule": "행위 자체를 주어·목적어로 쓸 때 동명사(-ing)나 to부정사(to + 동사원형)를 알맞게 배치하세요.",
                "pattern": "동명사/-ing ... + 동사 ... / 동사 + to + 동사원형",
                "sample": "Practicing regularly helps us {w} more smoothly.",
                "ko_guide": "'{k}' 단어를 활용해 행동의 목적이나 결과를 문장으로 써 보세요.",
                "keywords": ["to ", "ing "],
            },
        ],
        "advanced": [
            {
                "id": "subordinate_conjunction",
                "title": "양보·인과·조건 부사절(although, whereas, if/unless)",
                "rule": "대조나 조건을 명확히 드러내는 접속사를 사용해 복문을 구성해 보세요.",
                "pattern": "Although/While/If + 절, 주절",
                "sample": "Although the situation seemed tough, we chose to {w} it.",
                "ko_guide": "'{k}' 단어를 핵심으로 두고 대조·조건·인과 관계를 갖춘 문장을 써 보세요.",
                "keywords": ["although ", "though ", "while ", "whereas ", "if ", "unless ", "because "],
            },
            {
                "id": "passive_colligation",
                "title": "수동태 / 전치사·연어(collocation) 정확성",
                "rule": "행위의 대상이 강조되거나 특정 전치사·동사 결합이 필요한 문맥을 정확히 맞추세요.",
                "pattern": "주어 + be + 과거분사(+ by/with/to ...)",
                "sample": "Clear evidence was presented to {w} the claim.",
                "ko_guide": "'{k}' 단어의 품사와 어울리는 전치사·동사 형태를 신경 써서 작성해 보세요.",
                "keywords": ["was ", "were ", "is ", "are ", "been ", "to ", "with ", "in ", "for "],
            },
        ],
    }

    def _external_level_grammar(level):
        return _GRAMMAR_BY_LEVEL.get(level, _GRAMMAR_BY_LEVEL["basic"])

try:
    from core.ui import fw, hero, show_card, speak_bar
except ImportError:
    def fw():
        return {"use_container_width": True}

    def hero(level, title):
        st.title(f"{level.upper()} · {title}")

    def show_card(word, pos_ko, meaning, example):
        with st.container(border=True):
            st.markdown(f"## {html.escape(word)}")
            st.markdown(f"**{html.escape(pos_ko)}** · {html.escape(meaning)}")
            st.caption(f"예문: {example}")

    def speak_bar(items):
        for label, text in items:
            safe_text = text.replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ")
            st.components.v1.html(
                f"""
                <button onclick="const u=new SpeechSynthesisUtterance('{safe_text}'); u.lang='en-US'; speechSynthesis.speak(u);"
                        style="padding:4px 10px;border-radius:6px;border:1px solid #ccc;background:#f8f9fa;cursor:pointer;font-size:13px;">
                    {html.escape(label)}
                </button>
                """,
                height=38,
            )


# ───────── 로컬(st.session_state) 저장소 ─────────
def _local_store(level):
    key = f"_local_store_{level}"
    if key not in ss:
        ss[key] = {
            "star": set(),
            "known": set(),
            "missed": {},
            "acts": {},
            "quizzes": [],
            "writings": [],
        }
    ss[key].setdefault("writings", [])
    return ss[key]


def mark_word(level, word, kind):
    st_data = _local_store(level)
    if kind == "missed":
        st_data["missed"][word] = st_data["missed"].get(word, 0) + 1
    else:
        st_data[kind].add(word)


def unmark_word(level, word, kind):
    st_data = _local_store(level)
    if kind == "missed":
        st_data["missed"].pop(word, None)
    else:
        st_data[kind].discard(word)


def get_marks(level, kind):
    st_data = _local_store(level)
    if kind == "missed":
        return dict(st_data["missed"])
    return set(st_data[kind])


def save_act(level, kind, mode, status, position=None, score=None, total=None):
    st_data = _local_store(level)
    prev = st_data["acts"].get((kind, mode), {})
    st_data["acts"][(kind, mode)] = {
        "status": status,
        "last_position": position if position is not None else prev.get("last_position"),
        "score": score,
        "total": total,
    }


def get_act(level, kind, mode):
    return _local_store(level)["acts"].get((kind, mode))


def save_quiz(level, kind, label, total, first, hinted, shown):
    _local_store(level)["quizzes"].append({
        "kind": kind,
        "label": label,
        "total": total,
        "first": first,
        "hinted": hinted,
        "shown": shown,
    })


def save_writing(level, word, grammar_title, sentence, word_ok, grammar_ok):
    _local_store(level)["writings"].append({
        "word": word,
        "grammar": grammar_title,
        "sentence": sentence,
        "word_ok": word_ok,
        "grammar_ok": grammar_ok,
    })


def get_writings(level):
    return list(reversed(_local_store(level)["writings"]))


def level_progress(level):
    words = _words(level)
    known = get_marks(level, "known")
    return {
        "known": sum(1 for w in words if w in known),
        "words": max(len(words), 1),
    }


# ───────── 단어 및 세트 로직 ─────────
@st.cache_data
def _words(level):
    return {d["w"]: d for d in _external_level_words(level)}


@st.cache_data
def _grammars(level):
    return _external_level_grammar(level)


def _pos(level, w):
    return POS_KO[_words(level)[w]["pos"]]


def _sel(level):
    k = f"{level}_wsel"
    if k not in ss:
        ss[k] = dict(src="all", size=10, setno=0, shuffle=False)
    return ss[k]


def _source(level, src):
    allw = list(_words(level))
    if src == "all":
        return allw
    m = get_marks(level, "star" if src == "star" else "missed")
    return [w for w in allw if w in m]


def _sets(words, size):
    return [words[i:i + size] for i in range(0, len(words), size)]


def _current(level):
    sel = _sel(level)
    sets = _sets(_source(level, sel["src"]), sel["size"])
    if not sets:
        return [], ""
    j = min(sel["setno"], len(sets) - 1)
    name = {"star": "⭐ 저장한 단어", "missed": "❌ 틀린 단어", "all": "전체"}[sel["src"]]
    return sets[j], f"{name} · 세트 {j + 1}"


def _picker(level, ctx):
    sel = _sel(level)
    star, miss, known = (get_marks(level, k) for k in ("star", "missed", "known"))
    names = {
        "all": f"전체 ({len(_words(level))})",
        "star": f"⭐ 저장 ({len(star)})
