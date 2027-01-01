#!/usr/bin/env python3
"""Generate authentic Chinese (Mandarin Pinyin + Zhuyin + Hanzi) and Korean (Hangul)
curriculum data for EngMaster 2027 v5.0, plus HD Opus audio clips via edge-tts."""
import asyncio
import base64
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path("/home/antigravity/engmaster-2027")
DATA_OUT = ROOT / "data" / "zh_ko.json"
AUDIO_OUT = ROOT / "public" / "audio-zh-ko.json"

ZH_INITIALS = [
    {"py": "b", "zy": "ㄅ", "kh": "ប៉", "speak": "玻", "ex": "爸", "exPy": "bà", "exKh": "ប៉ា (ឪពុក)", "tip": "បបូរមាត់ទាំងពីរផ្អឹបគ្នា មិនបញ្ចេញខ្យល់"},
    {"py": "p", "zy": "ㄆ", "kh": "ផ", "speak": "坡", "ex": "怕", "exPy": "pà", "exKh": "ខ្លាច", "tip": "បបូរមាត់ផ្អឹបគ្នា រួចបញ្ចេញខ្យល់ខ្លាំង"},
    {"py": "m", "zy": "ㄇ", "kh": "ម៉", "speak": "摸", "ex": "妈", "exPy": "mā", "exKh": "ម៉ាក់ (ម្តាយ)", "tip": "សំឡេងចេញតាមច្រមុះ ដូច ម៉ ខ្មែរ"},
    {"py": "f", "zy": "ㄈ", "kh": "ហ្វ", "speak": "佛", "ex": "饭", "exPy": "fàn", "exKh": "បាយ", "tip": "ធ្មេញលើប៉ះបបូរមាត់ក្រោម ផ្លុំខ្យល់"},
    {"py": "d", "zy": "ㄉ", "kh": "ត", "speak": "得", "ex": "大", "exPy": "dà", "exKh": "ធំ", "tip": "ចុងអណ្តាតប៉ះអញ្ចាញធ្មេញលើ មិនបញ្ចេញខ្យល់"},
    {"py": "t", "zy": "ㄊ", "kh": "ថ", "speak": "特", "ex": "他", "exPy": "tā", "exKh": "គាត់ (ប្រុស)", "tip": "ដូច d តែបញ្ចេញខ្យល់ខ្លាំង"},
    {"py": "n", "zy": "ㄋ", "kh": "ន", "speak": "呢", "ex": "你", "exPy": "nǐ", "exKh": "អ្នក", "tip": "ចុងអណ្តាតប៉ះអញ្ចាញធ្មេញ សំឡេងច្រមុះ"},
    {"py": "l", "zy": "ㄌ", "kh": "ល", "speak": "勒", "ex": "来", "exPy": "lái", "exKh": "មក", "tip": "សំឡេងដូចអក្សរ ល ក្នុងភាសាខ្មែរ"},
    {"py": "g", "zy": "ㄍ", "kh": "ក", "speak": "哥", "ex": "哥", "exPy": "gē", "exKh": "បងប្រុស", "tip": "គល់អណ្តាតលើកប៉ះក្រអូមមាត់ មិនបញ្ចេញខ្យល់"},
    {"py": "k", "zy": "ㄎ", "kh": "ខ", "speak": "科", "ex": "看", "exPy": "kàn", "exKh": "មើល", "tip": "ដូច g តែបញ្ចេញខ្យល់ខ្លាំង"},
    {"py": "h", "zy": "ㄏ", "kh": "ហ", "speak": "喝", "ex": "好", "exPy": "hǎo", "exKh": "ល្អ", "tip": "ផ្លុំខ្យល់ចេញពីបំពង់ក ដូច ហ ធ្ងន់បន្តិច"},
    {"py": "j", "zy": "ㄐ", "kh": "ជី", "speak": "基", "ex": "家", "exPy": "jiā", "exKh": "ផ្ទះ / គ្រួសារ", "tip": "អណ្តាតរាប មិនបញ្ចេញខ្យល់ (គូជាមួយ i/ü)"},
    {"py": "q", "zy": "ㄑ", "kh": "ឈី", "speak": "欺", "ex": "去", "exPy": "qù", "exKh": "ទៅ", "tip": "ដូច j តែបញ្ចេញខ្យល់ខ្លាំង"},
    {"py": "x", "zy": "ㄒ", "kh": "ស៊ី", "speak": "希", "ex": "谢", "exPy": "xiè", "exKh": "អរគុណ", "tip": "ញញឹមតិចៗ ផ្លុំខ្យល់ស្រាល ដូច ស៊ី"},
    {"py": "zh", "zy": "ㄓ", "kh": "ចឺ", "speak": "知", "ex": "中", "exPy": "zhōng", "exKh": "កណ្តាល / ចិន", "tip": "បត់ចុងអណ្តាតឡើងលើ មិនបញ្ចេញខ្យល់"},
    {"py": "ch", "zy": "ㄔ", "kh": "ឆឺ", "speak": "吃", "ex": "吃", "exPy": "chī", "exKh": "ញ៉ាំ", "tip": "បត់ចុងអណ្តាតឡើងលើ រួចបញ្ចេញខ្យល់"},
    {"py": "sh", "zy": "ㄕ", "kh": "សឺ", "speak": "诗", "ex": "水", "exPy": "shuǐ", "exKh": "ទឹក", "tip": "បត់ចុងអណ្តាតឡើងលើ ផ្លុំខ្យល់ដូច សឺ"},
    {"py": "r", "zy": "ㄖ", "kh": "យឺ/រឺ", "speak": "日", "ex": "人", "exPy": "rén", "exKh": "មនុស្ស", "tip": "បត់ចុងអណ្តាតឡើងលើ ញ័រសំឡេងតិចៗ"},
    {"py": "z", "zy": "ㄗ", "kh": "ច៊ឺ", "speak": "资", "ex": "早", "exPy": "zǎo", "exKh": "ព្រឹក", "tip": "អណ្តាតត្រង់ប៉ះធ្មេញមុខ មិនបញ្ចេញខ្យល់"},
    {"py": "c", "zy": "ㄘ", "kh": "ឆ៊ឺ", "speak": "雌", "ex": "菜", "exPy": "cài", "exKh": "ម្ហូប / បន្លែ", "tip": "អណ្តាតត្រង់ បញ្ចេញខ្យល់ខ្លាំង"},
    {"py": "s", "zy": "ㄙ", "kh": "ស៊ឺ", "speak": "思", "ex": "三", "exPy": "sān", "exKh": "លេខ ៣", "tip": "អណ្តាតត្រង់ ផ្លុំខ្យល់ដូច ស៊ឺ"},
    {"py": "y", "zy": "ㄧ", "kh": "អ៊ី/យ", "speak": "衣", "ex": "一", "exPy": "yī", "exKh": "លេខ ១", "tip": "ព្យញ្ជនៈជំនួយនៅមុខស្រះ i ឬ ü"},
    {"py": "w", "zy": "ㄨ", "kh": "អ៊ូ/វ", "speak": "乌", "ex": "我", "exPy": "wǒ", "exKh": "ខ្ញុំ", "tip": "ព្យញ្ជនៈជំនួយនៅមុខស្រះ u"},
]

ZH_FINALS = [
    # 单韵母 (6 simple vowels)
    {"py": "a", "zy": "ㄚ", "group": "simple", "kh": "អា", "speak": "阿", "ex": "阿", "exPy": "ā", "exKh": "អា (ពាក្យហៅ)", "tip": "ហាមាត់ធំ អានច្បាស់ អា"},
    {"py": "o", "zy": "ㄛ", "group": "simple", "kh": "អូ/អ័រ", "speak": "哦", "ex": "我", "exPy": "wǒ", "exKh": "ខ្ញុំ", "tip": "បបូរមាត់មូលតូច អាន អូ/អ័រ"},
    {"py": "e", "zy": "ㄜ", "group": "simple", "kh": "អឺ", "speak": "鹅", "ex": "鹅", "exPy": "é", "exKh": "ក្ងាន", "tip": "មាត់បើកពាក់កណ្តាល អាន អឺ"},
    {"py": "i", "zy": "ㄧ", "group": "simple", "kh": "អ៊ី", "speak": "衣", "ex": "衣", "exPy": "yī", "exKh": "អាវ", "tip": "ញញឹមសំប៉ែត អាន អ៊ី"},
    {"py": "u", "zy": "ㄨ", "group": "simple", "kh": "អ៊ូ", "speak": "乌", "ex": "五", "exPy": "wǔ", "exKh": "លេខ ៥", "tip": "ស្រួចបបូរមាត់ អាន អ៊ូ"},
    {"py": "ü", "zy": "ㄩ", "group": "simple", "kh": "អ៊ីវ", "speak": "鱼", "ex": "鱼", "exPy": "yú", "exKh": "ត្រី", "tip": "ធ្វើមាត់មូលដូច អ៊ូ តែបញ្ចេញសំឡេង អ៊ី"},
    # 复韵母 (9 compound vowels)
    {"py": "ai", "zy": "ㄞ", "group": "compound", "kh": "អាយ", "speak": "爱", "ex": "爱", "exPy": "ài", "exKh": "ស្រឡាញ់", "tip": "ផ្សំពី a + i → អាយ"},
    {"py": "ei", "zy": "ㄟ", "group": "compound", "kh": "អ៊ើយ", "speak": "飞", "ex": "飞", "exPy": "fēi", "exKh": "ហោះ", "tip": "ផ្សំពី e + i → អ៊ើយ"},
    {"py": "ui", "zy": "ㄨㄟ", "group": "compound", "kh": "អួយ", "speak": "水", "ex": "水", "exPy": "shuǐ", "exKh": "ទឹក", "tip": "ផ្សំពី u + ei → អួយ"},
    {"py": "ao", "zy": "ㄠ", "group": "compound", "kh": "អៅ", "speak": "好", "ex": "好", "exPy": "hǎo", "exKh": "ល្អ", "tip": "ផ្សំពី a + o → អៅ"},
    {"py": "ou", "zy": "ㄡ", "group": "compound", "kh": "អូ", "speak": "口", "ex": "口", "exPy": "kǒu", "exKh": "មាត់", "tip": "ផ្សំពី o + u → អូ"},
    {"py": "iu", "zy": "ㄧㄡ", "group": "compound", "kh": "អ៊ីវ", "speak": "六", "ex": "六", "exPy": "liù", "exKh": "លេខ ៦", "tip": "ផ្សំពី i + ou → អ៊ីវ"},
    {"py": "ie", "zy": "ㄧㄝ", "group": "compound", "kh": "អៀ", "speak": "姐", "ex": "姐", "exPy": "jiě", "exKh": "បងស្រី", "tip": "ផ្សំពី i + e → អៀ"},
    {"py": "üe", "zy": "ㄩㄝ", "group": "compound", "kh": "អ៊ីវអេ", "speak": "月", "ex": "月", "exPy": "yuè", "exKh": "ព្រះច័ន្ទ / ខែ", "tip": "ផ្សំពី ü + e → យៀ/អ៊ីវអេ"},
    {"py": "er", "zy": "ㄦ", "group": "compound", "kh": "អឺរ", "speak": "二", "ex": "二", "exPy": "èr", "exKh": "លេខ ២", "tip": "អាន អឺ រួចបត់ចុងអណ្តាតឡើងលើ"},
    # 鼻韵母 (9 nasal vowels)
    {"py": "an", "zy": "ㄢ", "group": "nasal", "kh": "អាន", "speak": "安", "ex": "安", "exPy": "ān", "exKh": "សុខសាន្ត", "tip": "ស្រះច្រមុះមុខ a + n → អាន"},
    {"py": "en", "zy": "ㄣ", "group": "nasal", "kh": "អិន", "speak": "门", "ex": "门", "exPy": "mén", "exKh": "ទ្វារ", "tip": "ស្រះច្រមុះមុខ e + n → អិន"},
    {"py": "in", "zy": "ㄧㄣ", "group": "nasal", "kh": "អ៊ីន", "speak": "音", "ex": "音", "exPy": "yīn", "exKh": "សំឡេង", "tip": "ស្រះច្រមុះមុខ i + n → អ៊ីន"},
    {"py": "un", "zy": "ㄨㄣ", "group": "nasal", "kh": "អ៊ុន", "speak": "问", "ex": "问", "exPy": "wèn", "exKh": "សួរ", "tip": "ស្រះច្រមុះមុខ u + en → អ៊ុន"},
    {"py": "ün", "zy": "ㄩㄣ", "group": "nasal", "kh": "អ៊ីវន", "speak": "云", "ex": "云", "exPy": "yún", "exKh": "ពពក", "tip": "ស្រះច្រមុះមុខ ü + n → យ៊ីន/អ៊ីវន"},
    {"py": "ang", "zy": "ㄤ", "group": "nasal", "kh": "អាំង", "speak": "帮", "ex": "帮", "exPy": "bāng", "exKh": "ជួយ", "tip": "ស្រះច្រមុះក្រោយ a + ng → អាំង"},
    {"py": "eng", "zy": "ㄥ", "group": "nasal", "kh": "អឹង", "speak": "风", "ex": "风", "exPy": "fēng", "exKh": "ខ្យល់", "tip": "ស្រះច្រមុះក្រោយ e + ng → អឹង"},
    {"py": "ing", "zy": "ㄧㄥ", "group": "nasal", "kh": "អ៊ីង", "speak": "星", "ex": "星", "exPy": "xīng", "exKh": "ផ្កាយ", "tip": "ស្រះច្រមុះក្រោយ i + ng → អ៊ីង"},
    {"py": "ong", "zy": "ㄨㄥ", "group": "nasal", "kh": "អុង", "speak": "东", "ex": "东", "exPy": "dōng", "exKh": "ខាងកើត", "tip": "ស្រះច្រមុះក្រោយ o + ng → អុង"},
]

ZH_TONES = [
    {"tone": 1, "mark": "ˉ", "nameZh": "第一声 (阴平)", "nameKh": "សំឡេងទី ១ • ខ្ពស់ស្មើ", "curve": "55 ━━", "ex": "妈", "exPy": "mā", "exKh": "ម៉ាក់ (ម្តាយ)", "desc": "អានខ្ពស់ និងស្មើវែង ដូចច្រៀងសំឡេងខ្ពស់"},
    {"tone": 2, "mark": "ˊ", "nameZh": "第二声 (阳平)", "nameKh": "សំឡេងទី ២ • ឡើងខ្ពស់", "curve": "35 ╱", "ex": "麻", "exPy": "má", "exKh": "ល្ង / ស្ពឹក", "desc": "អានឡើងពីកណ្តាលទៅខ្ពស់ ដូចពេលសួរថា «ហាស?»"},
    {"tone": 3, "mark": "ˇ", "nameZh": "第三声 (上声)", "nameKh": "សំឡេងទី ៣ • ចុះរួចឡើង", "curve": "214 ╲╱", "ex": "马", "exPy": "mǎ", "exKh": "សេះ", "desc": "បន្ទាបសំឡេងចុះជ្រៅ រួចងើបឡើងវិញបន្តិច"},
    {"tone": 4, "mark": "ˋ", "nameZh": "第四声 (去声)", "nameKh": "សំឡេងទី ៤ • ធ្លាក់ចុះខ្លាំង", "curve": "51 ╲", "ex": "骂", "exPy": "mà", "exKh": "ជេរ / ស្តីបន្ទោស", "desc": "បញ្ចេញសំឡេងខ្លី ខ្លាំង ធ្លាក់ចុះលឿនដូចបញ្ជា"},
]

ZH_BLENDS = [
    {"init": "b", "final": "a", "tone": 4, "hanzi": "爸", "py": "bà", "kh": "ប៉ា", "meaning": "ប៉ា (ឪពុក)"},
    {"init": "m", "final": "a", "tone": 1, "hanzi": "妈", "py": "mā", "kh": "ម៉ា", "meaning": "ម៉ាក់ (ម្តាយ)"},
    {"init": "m", "final": "a", "tone": 3, "hanzi": "马", "py": "mǎ", "kh": "ម៉ា (ចុះឡើង)", "meaning": "សេះ"},
    {"init": "d", "final": "a", "tone": 4, "hanzi": "大", "py": "dà", "kh": "តា", "meaning": "ធំ"},
    {"init": "t", "final": "a", "tone": 1, "hanzi": "他", "py": "tā", "kh": "ថា", "meaning": "គាត់"},
    {"init": "n", "final": "i", "tone": 3, "hanzi": "你", "py": "nǐ", "kh": "នី", "meaning": "អ្នក"},
    {"init": "h", "final": "ao", "tone": 3, "hanzi": "好", "py": "hǎo", "kh": "ហៅ", "meaning": "ល្អ"},
    {"init": "w", "final": "o", "tone": 3, "hanzi": "我", "py": "wǒ", "kh": "វ័រ", "meaning": "ខ្ញុំ"},
    {"init": "sh", "final": "ui", "tone": 3, "hanzi": "水", "py": "shuǐ", "kh": "ស៊ួយ", "meaning": "ទឹក"},
    {"init": "f", "final": "an", "tone": 4, "hanzi": "饭", "py": "fàn", "kh": "ហ្វាន", "meaning": "បាយ"},
    {"init": "ch", "final": "i", "tone": 1, "hanzi": "吃", "py": "chī", "kh": "ឆឺ", "meaning": "ញ៉ាំ"},
    {"init": "k", "final": "an", "tone": 4, "hanzi": "看", "py": "kàn", "kh": "ខាន", "meaning": "មើល"},
    {"init": "l", "final": "ai", "tone": 2, "hanzi": "来", "py": "lái", "kh": "ឡាយ", "meaning": "មក"},
    {"init": "q", "final": "ü", "tone": 4, "hanzi": "去", "py": "qù", "kh": "ឈីវ", "meaning": "ទៅ"},
    {"init": "x", "final": "ie", "tone": 4, "hanzi": "谢", "py": "xiè", "kh": "សៀ", "meaning": "អរគុណ"},
    {"init": "zh", "final": "ong", "tone": 1, "hanzi": "中", "py": "zhōng", "kh": "ចុង", "meaning": "កណ្តាល / ចិន"},
    {"init": "g", "final": "ou", "tone": 3, "hanzi": "狗", "py": "gǒu", "kh": "កូវ", "meaning": "ឆ្កែ"},
    {"init": "m", "final": "ao", "tone": 1, "hanzi": "猫", "py": "māo", "kh": "ម៉ៅ", "meaning": "ឆ្មា"},
    {"init": "y", "final": "ü", "tone": 2, "hanzi": "鱼", "py": "yú", "kh": "អ៊ីវ", "meaning": "ត្រី"},
    {"init": "r", "final": "en", "tone": 2, "hanzi": "人", "py": "rén", "kh": "រិន/យិន", "meaning": "មនុស្ស"},
]

ZH_KIDS_WORDS = [
    # Numbers 1-10
    {"cat": "លេខ ១–១០", "hanzi": "一", "py": "yī", "parts": "y + i (១)", "khRead": "អ៊ី", "kh": "១ (មួយ)"},
    {"cat": "លេខ ១–១០", "hanzi": "二", "py": "èr", "parts": "er (៤)", "khRead": "អឺរ", "kh": "២ (ពីរ)"},
    {"cat": "លេខ ១–១០", "hanzi": "三", "py": "sān", "parts": "s + an (១)", "khRead": "សាន", "kh": "៣ (បី)"},
    {"cat": "លេខ ១–១០", "hanzi": "四", "py": "sì", "parts": "s + i (៤)", "khRead": "ស៊ឺ", "kh": "៤ (បួន)"},
    {"cat": "លេខ ១–១០", "hanzi": "五", "py": "wǔ", "parts": "w + u (៣)", "khRead": "អ៊ូ", "kh": "៥ (ប្រាំ)"},
    {"cat": "លេខ ១–១០", "hanzi": "六", "py": "liù", "parts": "l + iu (៤)", "khRead": "លីវ", "kh": "៦ (ប្រាំមួយ)"},
    {"cat": "លេខ ១–១០", "hanzi": "七", "py": "qī", "parts": "q + i (១)", "khRead": "ឈី", "kh": "៧ (ប្រាំពីរ)"},
    {"cat": "លេខ ១–១០", "hanzi": "八", "py": "bā", "parts": "b + a (១)", "khRead": "ប៉ា", "kh": "៨ (ប្រាំបី)"},
    {"cat": "លេខ ១–១០", "hanzi": "九", "py": "jiǔ", "parts": "j + iu (៣)", "khRead": "ជីវ", "kh": "៩ (ប្រាំបួន)"},
    {"cat": "លេខ ១–១០", "hanzi": "十", "py": "shí", "parts": "sh + i (២)", "khRead": "សឺ", "kh": "១០ (ដប់)"},
    # Family
    {"cat": "គ្រួសារ", "hanzi": "爸爸", "py": "bàba", "parts": "b + a", "khRead": "ប៉ាប៉ា", "kh": "ប៉ា (ឪពុក)"},
    {"cat": "គ្រួសារ", "hanzi": "妈妈", "py": "māma", "parts": "m + a", "khRead": "ម៉ាម៉ា", "kh": "ម៉ាក់ (ម្តាយ)"},
    {"cat": "គ្រួសារ", "hanzi": "哥哥", "py": "gēge", "parts": "g + e", "khRead": "កឺកឹ", "kh": "បងប្រុស"},
    {"cat": "គ្រួសារ", "hanzi": "姐姐", "py": "jiějie", "parts": "j + ie", "khRead": "ជៀជៀ", "kh": "បងស្រី"},
    {"cat": "គ្រួសារ", "hanzi": "弟弟", "py": "dìdi", "parts": "d + i", "khRead": "ទីទិ", "kh": "ប្អូនប្រុស"},
    {"cat": "គ្រួសារ", "hanzi": "妹妹", "py": "mèimei", "parts": "m + ei", "khRead": "ម៉ើយម៉ើយ", "kh": "ប្អូនស្រី"},
    # Animals
    {"cat": "សត្វ", "hanzi": "猫", "py": "māo", "parts": "m + ao (១)", "khRead": "ម៉ៅ", "kh": "ឆ្មា"},
    {"cat": "សត្វ", "hanzi": "狗", "py": "gǒu", "parts": "g + ou (៣)", "khRead": "កូវ", "kh": "ឆ្កែ"},
    {"cat": "សត្វ", "hanzi": "鱼", "py": "yú", "parts": "y + ü (២)", "khRead": "អ៊ីវ", "kh": "ត្រី"},
    {"cat": "សត្វ", "hanzi": "鸟", "py": "niǎo", "parts": "n + iao (៣)", "khRead": "នៀវ", "kh": "បក្សី / ចាប"},
    {"cat": "សត្វ", "hanzi": "马", "py": "mǎ", "parts": "m + a (៣)", "khRead": "ម៉ា", "kh": "សេះ"},
    # Colors & Nature
    {"cat": "ពណ៌ & ធម្មជាតិ", "hanzi": "红色", "py": "hóngsè", "parts": "h+ong • s+e", "khRead": "ហុងសឺ", "kh": "ពណ៌ក្រហម"},
    {"cat": "ពណ៌ & ធម្មជាតិ", "hanzi": "蓝色", "py": "lánsè", "parts": "l+an • s+e", "khRead": "ឡានសឺ", "kh": "ពណ៌ខៀវ"},
    {"cat": "ពណ៌ & ធម្មជាតិ", "hanzi": "太阳", "py": "tàiyáng", "parts": "t+ai • y+ang", "khRead": "ថាយយ៉ាំង", "kh": "ព្រះអាទិត្យ"},
    {"cat": "ពណ៌ & ធម្មជាតិ", "hanzi": "月亮", "py": "yuèliang", "parts": "y+üe • l+iang", "khRead": "យៀលាំង", "kh": "ព្រះច័ន្ទ"},
    # Food & Drink
    {"cat": "អាហារ & ផ្លែឈើ", "hanzi": "米饭", "py": "mǐfàn", "parts": "m+i • f+an", "khRead": "មីហ្វាន", "kh": "បាយ"},
    {"cat": "អាហារ & ផ្លែឈើ", "hanzi": "水", "py": "shuǐ", "parts": "sh + ui (៣)", "khRead": "ស៊ួយ", "kh": "ទឹក"},
    {"cat": "អាហារ & ផ្លែឈើ", "hanzi": "苹果", "py": "píngguǒ", "parts": "p+ing • g+uo", "khRead": "ភីងក័រ", "kh": "ផ្លែប៉ោម"},
    {"cat": "អាហារ & ផ្លែឈើ", "hanzi": "香蕉", "py": "xiāngjiāo", "parts": "x+iang • j+iao", "khRead": "សាំងជៀវ", "kh": "ចេក"},
    {"cat": "អាហារ & ផ្លែឈើ", "hanzi": "茶", "py": "chá", "parts": "ch + a (២)", "khRead": "ឆា", "kh": "តែ"},
]

ZH_DAILY = [
    # Greetings
    {"topic": "សួរសុខទុក្ខ", "hanzi": "你好！", "py": "Nǐ hǎo!", "khRead": "នី ហៅ!", "kh": "សួស្ដី!", "grammar": "你 (អ្នក) + 好 (ល្អ) — ពាក្យសួរសុខទុក្ខទូទៅបំផុត"},
    {"topic": "សួរសុខទុក្ខ", "hanzi": "早上好！", "py": "Zǎoshang hǎo!", "khRead": "ចៅសាំង ហៅ!", "kh": "អរុណសួស្ដី!", "grammar": "早上 (ពេលព្រឹក) + 好 (ល្អ)"},
    {"topic": "សួរសុខទុក្ខ", "hanzi": "晚上好！", "py": "Wǎnshang hǎo!", "khRead": "វ៉ាន់សាំង ហៅ!", "kh": "សាយ័ន្តសួស្ដី / រាត្រីសួស្ដី!", "grammar": "晚上 (ពេលល្ងាច/យប់) + 好 (ល្អ)"},
    {"topic": "សួរសុខទុក្ខ", "hanzi": "谢谢你！", "py": "Xièxie nǐ!", "khRead": "សៀសៀ នី!", "kh": "អរគុណអ្នក!", "grammar": "谢谢 (អរគុណ) + 你 (អ្នក)"},
    {"topic": "សួរសុខទុក្ខ", "hanzi": "不客气。", "py": "Bú kèqi.", "khRead": "ពូ ខឺឈី", "kh": "មិនអីទេ (ឆ្លើយតបពេលគេអរគុណ)។", "grammar": "不 (មិន) + 客气 (គួរសម/ក្រែងចិត្ត)"},
    {"topic": "សួរសុខទុក្ខ", "hanzi": "对不起。", "py": "Duìbuqǐ.", "khRead": "តួយពូឈី", "kh": "សុំទោស។", "grammar": "ប្រើសម្រាប់សុំទោសពេលធ្វើខុស"},
    {"topic": "សួរសុខទុក្ខ", "hanzi": "再见！", "py": "Zàijiàn!", "khRead": "ចាយជៀន!", "kh": "លាហើយ! ជួបគ្នាពេលក្រោយ!", "grammar": "再 (ម្តងទៀត) + 见 (ជួប)"},
    # Introduction
    {"topic": "ណែនាំខ្លួន", "hanzi": "你好吗？", "py": "Nǐ hǎo ma?", "khRead": "នី ហៅ ម៉ា?", "kh": "តើអ្នកសុខសប្បាយទេ?", "grammar": "吗 (ma) ដាក់ចុងប្រយោគដើម្បីបង្កើតជាសំណួរ (ទេ?)"},
    {"topic": "ណែនាំខ្លួន", "hanzi": "我很好，谢谢。", "py": "Wǒ hěn hǎo, xièxie.", "khRead": "វ័រ ហិន ហៅ, សៀសៀ", "kh": "ខ្ញុំសុខសប្បាយទេ អរគុណ។", "grammar": "很 (ណាស់) ដាក់មុខគុណនាម 好"},
    {"topic": "ណែនាំខ្លួន", "hanzi": "你叫什么名字？", "py": "Nǐ jiào shénme míngzi?", "khRead": "នី ជៀវ សិនម៉ឹ មីងជឺ?", "kh": "តើអ្នកឈ្មោះអ្វី?", "grammar": "叫 (ហៅ/ឈ្មោះ) + 什么 (អ្វី) + 名字 (ឈ្មោះ)"},
    {"topic": "ណែនាំខ្លួន", "hanzi": "我是柬埔寨人。", "py": "Wǒ shì Jiǎnpǔzhài rén.", "khRead": "វ័រ ស៊ឺ ជៀនភូឆាយ រិន", "kh": "ខ្ញុំជាជនជាតិកម្ពុជា។", "grammar": "是 (ជា) + 柬埔寨 (កម្ពុជា) + 人 (មនុស្ស)"},
    {"topic": "ណែនាំខ្លួន", "hanzi": "很高兴认识你。", "py": "Hěn gāoxìng rènshi nǐ.", "khRead": "ហិន កៅស៊ីង រិនស៊ឺ នី", "kh": "រីករាយណាស់ដែលបានស្គាល់អ្នក។", "grammar": "高兴 (រីករាយ) + 认识 (ស្គាល់)"},
    # Dining
    {"topic": "ហូបបាយ", "hanzi": "我饿了。", "py": "Wǒ è le.", "khRead": "វ័រ អឺ ឡឹ", "kh": "ខ្ញុំឃ្លានហើយ។", "grammar": "饿 (ឃ្លាន) + 了 (ហើយ — បង្ហាញការផ្លាស់ប្តូរស្ថានភាព)"},
    {"topic": "ហូបបាយ", "hanzi": "我想喝水。", "py": "Wǒ xiǎng hē shuǐ.", "khRead": "វ័រ សាំង ហឺ ស៊ួយ", "kh": "ខ្ញុំចង់ផឹកទឹក។", "grammar": "想 (ចង់) + 喝 (ផឹក) + 水 (ទឹក)"},
    {"topic": "ហូបបាយ", "hanzi": "这个很好吃！", "py": "Zhège hěn hǎochī!", "khRead": "ចឺកឹ ហិន ហៅឆឺ!", "kh": "មួយនេះឆ្ងាញ់ណាស់!", "grammar": "这个 (មួយនេះ) + 好吃 (ឆ្ងាញ់)"},
    {"topic": "ហូបបាយ", "hanzi": "请给我菜单。", "py": "Qǐng gěi wǒ càidān.", "khRead": "ឈីង កើយ វ័រ ឆាយតាន", "kh": "សូមឱ្យបញ្ជីមុខម្ហូបមកខ្ញុំ។", "grammar": "请 (សូម) + 给 (ឱ្យ) + 菜单 (ម៉ឺនុយម្ហូប)"},
    {"topic": "ហូបបាយ", "hanzi": "买单，谢谢。", "py": "Mǎidān, xièxie.", "khRead": "ម៉ាយតាន, សៀសៀ", "kh": "គិតលុយផង អរគុណ។", "grammar": "买单 (គិតលុយនៅភោជនីយដ្ឋាន)"},
    # Shopping
    {"topic": "ទិញឥវ៉ាន់", "hanzi": "这个多少钱？", "py": "Zhège duōshao qián?", "khRead": "ចឺកឹ ត័រសៅ ឈៀន?", "kh": "មួយនេះតម្លៃប៉ុន្មាន?", "grammar": "多少 (ប៉ុន្មាន) + 钱 (លុយ)"},
    {"topic": "ទិញឥវ៉ាន់", "hanzi": "太贵了！", "py": "Tài guì le!", "khRead": "ថាយ កួយ ឡឹ!", "kh": "ថ្លៃពេកហើយ!", "grammar": "太...了 (...ពេកហើយ) + 贵 (ថ្លៃ)"},
    {"topic": "ទិញឥវ៉ាន់", "hanzi": "可以便宜一点吗？", "py": "Kěyǐ piányi yìdiǎn ma?", "khRead": "ខឺអ៊ី ភៀនអ៊ី អ៊ីតៀន ម៉ា?", "kh": "អាចចុះថ្លៃបន្តិចបានទេ?", "grammar": "可以 (អាច) + 便宜 (ថោក/ចុះថ្លៃ) + 一点 (បន្តិច)"},
    {"topic": "ទិញឥវ៉ាន់", "hanzi": "我要这个。", "py": "Wǒ yào zhège.", "khRead": "វ័រ យ៉ៅ ចឺកឹ", "kh": "ខ្ញុំយកមួយនេះ។", "grammar": "要 (ចង់បាន/យក) + 这个 (មួយនេះ)"},
    # Family & Kids / School
    {"topic": "គ្រួសារ & សាលា", "hanzi": "我爱我的家人。", "py": "Wǒ ài wǒ de jiārén.", "khRead": "វ័រ អាយ វ័រ តឹ ជៀរិន", "kh": "ខ្ញុំស្រឡាញ់គ្រួសាររបស់ខ្ញុំ។", "grammar": "我的 (របស់ខ្ញុំ) + 家人 (គ្រួសារ)"},
    {"topic": "គ្រួសារ & សាលា", "hanzi": "我在学中文。", "py": "Wǒ zài xué Zhōngwén.", "khRead": "វ័រ ចាយ សៀ ចុងវិន", "kh": "ខ្ញុំកំពុងរៀនភាសាចិន។", "grammar": "在 (កំពុង) + 学 (រៀន) + 中文 (ភាសាចិន)"},
    {"topic": "គ្រួសារ & សាលា", "hanzi": "请再说一遍。", "py": "Qǐng zài shuō yíbiàn.", "khRead": "ឈីង ចាយ ស័រ អ៊ីពៀន", "kh": "សូមនិយាយម្តងទៀត។", "grammar": "请 (សូម) + 再说 (និយាយម្តងទៀត) + 一遍 (មួយដង)"},
    {"topic": "គ្រួសារ & សាលា", "hanzi": "我听懂了。", "py": "Wǒ tīngdǒng le.", "khRead": "វ័រ ធីងតុង ឡឹ", "kh": "ខ្ញុំស្តាប់យល់ហើយ។", "grammar": "听 (ស្តាប់) + 懂 (យល់)"},
    # Travel & Work
    {"topic": "ដំណើរ & ការងារ", "hanzi": "请问，洗手间在哪里？", "py": "Qǐngwèn, xǐshǒujiān zài nǎlǐ?", "khRead": "ឈីងវិន, ស៊ីសូវជៀន ចាយ ណាលី?", "kh": "សុំសួរ តើបន្ទប់ទឹកនៅឯណា?", "grammar": "请问 (សុំសួរ) + 在哪里 (នៅឯណា)"},
    {"topic": "ដំណើរ & ការងារ", "hanzi": "现在几点了？", "py": "Xiànzài jǐdiǎn le?", "khRead": "សៀនចាយ ជីតៀន ឡឹ?", "kh": "ឥឡូវម៉ោងប៉ុន្មានហើយ?", "grammar": "现在 (ឥឡូវ) + 几点 (ម៉ោងប៉ុន្មាន)"},
    {"topic": "ដំណើរ & ការងារ", "hanzi": "请帮我一下。", "py": "Qǐng bāng wǒ yíxià.", "khRead": "ឈីង ប៉ាំង វ័រ អ៊ីសៀ", "kh": "សូមជួយខ្ញុំបន្តិច។", "grammar": "帮 (ជួយ) + 一下 (បន្តិច ដើម្បីឱ្យសម្តីគួរសម)"},
    {"topic": "ដំណើរ & ការងារ", "hanzi": "没问题！", "py": "Méi wèntí!", "khRead": "ម៉ើយ វិនធី!", "kh": "គ្មានបញ្ហាទេ!", "grammar": "没 (គ្មាន) + 问题 (បញ្ហា)"},
    {"topic": "ដំណើរ & ការងារ", "hanzi": "祝你今天愉快！", "py": "Zhù nǐ jīntiān yúkuài!", "khRead": "ជូ នី ជីនធៀន អ៊ីវខ្វាយ!", "kh": "សូមជូនពរអ្នកឱ្យមានថ្ងៃដ៏រីករាយ!", "grammar": "祝 (ជូនពរ) + 今天 (ថ្ងៃនេះ) + 愉快 (រីករាយ)"},
]

KO_CONSONANTS = [
    # 14 basic consonants (기본 자음)
    {"jamo": "ㄱ", "group": "basic", "name": "기역", "rom": "g / k", "kh": "ក / គ", "speak": "가", "ex": "가방", "exRom": "gabang", "exKh": "កាបូប", "tip": "ដើមពាក្យអានស្រាល ក/គ នៅចុងពាក្យប្រកបមេ ក"},
    {"jamo": "ㄴ", "group": "basic", "name": "니은", "rom": "n", "kh": "ន", "speak": "나", "ex": "나무", "exRom": "namu", "exKh": "ដើមឈើ", "tip": "សំឡេង ន ដូចភាសាខ្មែរ"},
    {"jamo": "ㄷ", "group": "basic", "name": "디귿", "rom": "d / t", "kh": "ត / ទ", "speak": "다", "ex": "다리", "exRom": "dari", "exKh": "ស្ពាន / ជើង", "tip": "ដើមពាក្យអានស្រាល ត/ទ"},
    {"jamo": "ㄹ", "group": "basic", "name": "리을", "rom": "r / l", "kh": "រ / ល", "speak": "라", "ex": "라면", "exRom": "ramyeon", "exKh": "មីកូរ៉េ", "tip": "នៅដើមព្យាង្គអាន រ នៅចុងព្យាង្គអាន ល"},
    {"jamo": "ㅁ", "group": "basic", "name": "미음", "rom": "m", "kh": "ម", "speak": "마", "ex": "마음", "exRom": "maeum", "exKh": "ចិត្ត", "tip": "រូបរាងដូចមាត់ (口) អាន ម"},
    {"jamo": "ㅂ", "group": "basic", "name": "비읍", "rom": "b / p", "kh": "ប / ព", "speak": "바", "ex": "바다", "exRom": "bada", "exKh": "សមុទ្រ", "tip": "ដើមពាក្យអានស្រាល ប/ព"},
    {"jamo": "ㅅ", "group": "basic", "name": "시옷", "rom": "s", "kh": "ស", "speak": "사", "ex": "사과", "exRom": "sagwa", "exKh": "ផ្លែប៉ោម", "tip": "អាន ស (ពេលជួបស្រះ ㅣ អាន ស៊ី/ស៊្យ)"},
    {"jamo": "ㅇ", "group": "basic", "name": "이응", "rom": "- / ng", "kh": "គ្មានសំឡេង / ង", "speak": "아", "ex": "아이", "exRom": "ai", "exKh": "ក្មេង", "tip": "នៅដើមព្យាង្គគ្មានសំឡេង នៅចុងព្យាង្គប្រកបមេ ង"},
    {"jamo": "ㅈ", "group": "basic", "name": "지읒", "rom": "j", "kh": "ច / ជ", "speak": "자", "ex": "자다", "exRom": "jada", "exKh": "គេង", "tip": "អានស្រាល ច/ជ មិនបញ្ចេញខ្យល់"},
    {"jamo": "ㅊ", "group": "basic", "name": "치읓", "rom": "ch", "kh": "ឆ", "speak": "차", "ex": "차", "exRom": "cha", "exKh": "តែ / ឡាន", "tip": "ដូច ㅈ តែបញ្ចេញខ្យល់ខ្លាំង ឆ"},
    {"jamo": "ㅋ", "group": "basic", "name": "키읔", "rom": "k", "kh": "ខ", "speak": "카", "ex": "코", "exRom": "ko", "exKh": "ច្រមុះ", "tip": "ដូច ㄱ តែបញ្ចេញខ្យល់ខ្លាំង ខ"},
    {"jamo": "ㅌ", "group": "basic", "name": "티읕", "rom": "t", "kh": "ថ", "speak": "타", "ex": "토끼", "exRom": "tokki", "exKh": "ទន្សាយ", "tip": "ដូច ㄷ តែបញ្ចេញខ្យល់ខ្លាំង ថ"},
    {"jamo": "ㅍ", "group": "basic", "name": "피읖", "rom": "p", "kh": "ផ", "speak": "파", "ex": "포도", "exRom": "podo", "exKh": "ទំពាំងបាយជូរ", "tip": "ដូច ㅂ តែបញ្ចេញខ្យល់ខ្លាំង ផ"},
    {"jamo": "ㅎ", "group": "basic", "name": "히읗", "rom": "h", "kh": "ហ", "speak": "하", "ex": "하늘", "exRom": "haneul", "exKh": "មេឃ", "tip": "សំឡេង ហ ដូចភាសាខ្មែរ"},
    # 5 double consonants (쌍자음)
    {"jamo": "ㄲ", "group": "double", "name": "쌍기역", "rom": "kk", "kh": "ក់ (តឹង)", "speak": "까", "ex": "까치", "exRom": "kkachi", "exKh": "សត្វកាក់", "tip": "សំឡេង ក តឹងខ្លាំង មិនមានខ្យល់"},
    {"jamo": "ㄸ", "group": "double", "name": "쌍디귿", "rom": "tt", "kh": "ត់ (តឹង)", "speak": "따", "ex": "딸기", "exRom": "ttalgi", "exKh": "ផ្លែស្ត្រប៊ឺរី", "tip": "សំឡេង ត តឹងខ្លាំង មិនមានខ្យល់"},
    {"jamo": "ㅃ", "group": "double", "name": "쌍비읍", "rom": "pp", "kh": "ប៉ (តឹង)", "speak": "빠", "ex": "빵", "exRom": "ppang", "exKh": "នំប៉័ង", "tip": "សំឡេង ប៉ តឹងខ្លាំង មិនមានខ្យល់"},
    {"jamo": "ㅆ", "group": "double", "name": "쌍시옷", "rom": "ss", "kh": "ស៊ (តឹង)", "speak": "싸", "ex": "쌀", "exRom": "ssal", "exKh": "អង្ករ", "tip": "សំឡេង ស តឹងច្បាស់"},
    {"jamo": "ㅉ", "group": "double", "name": "쌍지읒", "rom": "jj", "kh": "ច់ (តឹង)", "speak": "짜", "ex": "짜다", "exRom": "jjada", "exKh": "ប្រៃ", "tip": "សំឡេង ច តឹងខ្លាំង មិនមានខ្យល់"},
]

KO_VOWELS = [
    # 10 basic vowels (기본 모음)
    {"jamo": "ㅏ", "group": "basic", "syl": "아", "rom": "a", "kh": "អា", "speak": "아", "ex": "아이", "exRom": "ai", "exKh": "ក្មេង", "tip": "សរសេរឈរខាងស្តាំព្យញ្ជនៈ (ឧ. 가 កា)"},
    {"jamo": "ㅑ", "group": "basic", "syl": "야", "rom": "ya", "kh": "យ៉ា", "speak": "야", "ex": "야구", "exRom": "yagu", "exKh": "កីឡាបេស្បល", "tip": "ថែមឆ្នូត ១ លើ ㅏ → បន្ថែមសំឡេង យ (យ៉ា)"},
    {"jamo": "ㅓ", "group": "basic", "syl": "어", "rom": "eo", "kh": "អ៊័រ/អ", "speak": "어", "ex": "어머니", "exRom": "eomeoni", "exKh": "ម្តាយ", "tip": "ហាមាត់ធំជាង ㅗ អាន អ៊័រ/អ"},
    {"jamo": "ㅕ", "group": "basic", "syl": "여", "rom": "yeo", "kh": "យ៉័រ/យ៉", "speak": "여", "ex": "여름", "exRom": "yeoreum", "exKh": "រដូវក្តៅ", "tip": "ថែមឆ្នូត ១ លើ ㅓ → យ៉័រ"},
    {"jamo": "ㅗ", "group": "basic", "syl": "오", "rom": "o", "kh": "អូ", "speak": "오", "ex": "오리", "exRom": "ori", "exKh": "ទា", "tip": "សរសេរដេកក្រោមព្យញ្ជនៈ បបូរមាត់មូល (ឧ. 고 កូ)"},
    {"jamo": "ㅛ", "group": "basic", "syl": "요", "rom": "yo", "kh": "យ៉ូ", "speak": "요", "ex": "요리", "exRom": "yori", "exKh": "ធ្វើម្ហូប", "tip": "ថែមឆ្នូត ១ លើ ㅗ → យ៉ូ"},
    {"jamo": "ㅜ", "group": "basic", "syl": "우", "rom": "u", "kh": "អ៊ូ", "speak": "우", "ex": "우유", "exRom": "uyu", "exKh": "ទឹកដោះគោ", "tip": "សរសេរដេកក្រោមព្យញ្ជនៈ ស្រួចមាត់ អ៊ូ"},
    {"jamo": "ㅠ", "group": "basic", "syl": "유", "rom": "yu", "kh": "យ៉ូ/យូ", "speak": "유", "ex": "유리", "exRom": "yuri", "exKh": "កញ្ចក់", "tip": "ថែមឆ្នូត ១ លើ ㅜ → យូ"},
    {"jamo": "ㅡ", "group": "basic", "syl": "으", "rom": "eu", "kh": "អឺ", "speak": "으", "ex": "으뜸", "exRom": "eutteum", "exKh": "លេខមួយ", "tip": "ញញឹមមាត់ត្រង់ អាន អឺ"},
    {"jamo": "ㅣ", "group": "basic", "syl": "이", "rom": "i", "kh": "អ៊ី", "speak": "이", "ex": "이름", "exRom": "ireum", "exKh": "ឈ្មោះ", "tip": "ឆ្នូតឈរ ១ សំឡេង អ៊ី"},
    # 11 compound vowels (복합 모음)
    {"jamo": "ㅐ", "group": "compound", "syl": "애", "rom": "ae", "kh": "អែ", "speak": "애", "ex": "개", "exRom": "gae", "exKh": "ឆ្កែ", "tip": "ផ្សំ ㅏ + ㅣ → អែ"},
    {"jamo": "ㅒ", "group": "compound", "syl": "얘", "rom": "yae", "kh": "យ៉ែ", "speak": "얘", "ex": "얘기", "exRom": "yaegi", "exKh": "រឿងនិទាន", "tip": "ផ្សំ ㅑ + ㅣ → យ៉ែ"},
    {"jamo": "ㅔ", "group": "compound", "syl": "에", "rom": "e", "kh": "អេ", "speak": "에", "ex": "네", "exRom": "ne", "exKh": "បាទ / ចាស", "tip": "ផ្សំ ㅓ + ㅣ → អេ"},
    {"jamo": "ㅖ", "group": "compound", "syl": "예", "rom": "ye", "kh": "យ៉េ", "speak": "예", "ex": "예쁘다", "exRom": "yeppeuda", "exKh": "ស្អាត", "tip": "ផ្សំ ㅕ + ㅣ → យ៉េ"},
    {"jamo": "ㅘ", "group": "compound", "syl": "와", "rom": "wa", "kh": "វ៉ា", "speak": "와", "ex": "과일", "exRom": "gwail", "exKh": "ផ្លែឈើ", "tip": "ផ្សំ ㅗ + ㅏ → វ៉ា"},
    {"jamo": "ㅙ", "group": "compound", "syl": "왜", "rom": "wae", "kh": "វ៉ែ", "speak": "왜", "ex": "왜", "exRom": "wae", "exKh": "ហេតុអ្វី", "tip": "ផ្សំ ㅗ + ㅐ → វ៉ែ"},
    {"jamo": "ㅚ", "group": "compound", "syl": "외", "rom": "oe", "kh": "វ៉េ", "speak": "외", "ex": "외국", "exRom": "oeguk", "exKh": "បរទេស", "tip": "ផ្សំ ㅗ + ㅣ → វ៉េ"},
    {"jamo": "ㅝ", "group": "compound", "syl": "워", "rom": "wo", "kh": "វ័រ", "speak": "워", "ex": "원", "exRom": "won", "exKh": "ប្រាក់វ៉ុន", "tip": "ផ្សំ ㅜ + ㅓ → វ័រ"},
    {"jamo": "ㅞ", "group": "compound", "syl": "웨", "rom": "we", "kh": "វ៉េ", "speak": "웨", "ex": "웨딩", "exRom": "weding", "exKh": "អាពាហ៍ពិពាហ៍", "tip": "ផ្សំ ㅜ + ㅔ → វ៉េ"},
    {"jamo": "ㅟ", "group": "compound", "syl": "위", "rom": "wi", "kh": "វី", "speak": "위", "ex": "위", "exRom": "wi", "exKh": "ខាងលើ", "tip": "ផ្សំ ㅜ + ㅣ → វី"},
    {"jamo": "ㅢ", "group": "compound", "syl": "의", "rom": "ui", "kh": "អឺយ", "speak": "의", "ex": "의자", "exRom": "uija", "exKh": "កៅអី", "tip": "ផ្សំ ㅡ + ㅣ → អឺយ"},
]

KO_KIDS_WORDS = [
    # Numbers 1-10 (Native Korean)
    {"cat": "លេខ ១–១០", "hangul": "하나", "rom": "hana", "parts": "ㅎ+ㅏ • ㄴ+ㅏ", "khRead": "ហាណា", "kh": "១ (មួយ)"},
    {"cat": "លេខ ១–១០", "hangul": "둘", "rom": "dul", "parts": "ㄷ+ㅜ+ㄹ", "khRead": "ទុល", "kh": "២ (ពីរ)"},
    {"cat": "លេខ ១–១០", "hangul": "셋", "rom": "set", "parts": "ㅅ+ㅔ+ㅅ", "khRead": "សេត", "kh": "៣ (បី)"},
    {"cat": "លេខ ១–១០", "hangul": "넷", "rom": "net", "parts": "ㄴ+ㅔ+ㅅ", "khRead": "ណេត", "kh": "៤ (បួន)"},
    {"cat": "លេខ ១–១០", "hangul": "다섯", "rom": "daseot", "parts": "ㄷ+ㅏ • ㅅ+ㅓ+ㅅ", "khRead": "តាសត", "kh": "៥ (ប្រាំ)"},
    {"cat": "លេខ ១–១០", "hangul": "여섯", "rom": "yeoseot", "parts": "ㅇ+ㅕ • ㅅ+ㅓ+ㅅ", "khRead": "យ៉សត", "kh": "៦ (ប្រាំមួយ)"},
    {"cat": "លេខ ១–១០", "hangul": "일곱", "rom": "ilgop", "parts": "ㅇ+ㅣ+ㄹ • ㄱ+ㅗ+ㅂ", "khRead": "អ៊ីលកុប", "kh": "៧ (ប្រាំពីរ)"},
    {"cat": "លេខ ១–១០", "hangul": "여덟", "rom": "yeodeol", "parts": "ㅇ+ㅕ • ㄷ+ㅓ+ㄼ", "khRead": "យ៉តុល", "kh": "៨ (ប្រាំបី)"},
    {"cat": "លេខ ១–១០", "hangul": "아홉", "rom": "ahop", "parts": "ㅇ+ㅏ • ㅎ+ㅗ+ㅂ", "khRead": "អាហុប", "kh": "៩ (ប្រាំបួន)"},
    {"cat": "លេខ ១–១០", "hangul": "열", "rom": "yeol", "parts": "ㅇ+ㅕ+ㄹ", "khRead": "យ៉ុល", "kh": "១០ (ដប់)"},
    # Family
    {"cat": "គ្រួសារ", "hangul": "엄마", "rom": "eomma", "parts": "ㅇ+ㅓ+ㅁ • ㅁ+ㅏ", "khRead": "អ៊ុមម៉ា", "kh": "ម៉ាក់ (ម្តាយ)"},
    {"cat": "គ្រួសារ", "hangul": "아빠", "rom": "appa", "parts": "ㅇ+ㅏ • ㅃ+ㅏ", "khRead": "អាប៉ា", "kh": "ប៉ា (ឪពុក)"},
    {"cat": "គ្រួសារ", "hangul": "오빠", "rom": "oppa", "parts": "ㅇ+ㅗ • ㅃ+ㅏ", "khRead": "អូប៉ា", "kh": "បងប្រុស (ស្រីហៅ)"},
    {"cat": "គ្រួសារ", "hangul": "형", "rom": "hyeong", "parts": "ㅎ+ㅕ+ㅇ", "khRead": "ហ្យ៉ុង", "kh": "បងប្រុស (ប្រុសហៅ)"},
    {"cat": "គ្រួសារ", "hangul": "언니", "rom": "eonni", "parts": "ㅇ+ㅓ+ㄴ • ㄴ+ㅣ", "khRead": "អន់នី", "kh": "បងស្រី (ស្រីហៅ)"},
    {"cat": "គ្រួសារ", "hangul": "동생", "rom": "dongsaeng", "parts": "ㄷ+ㅗ+ㅇ • ㅅ+ㅐ+ㅇ", "khRead": "តុងសែង", "kh": "ប្អូន (ប្រុស/ស្រី)"},
    # Animals
    {"cat": "សត្វ", "hangul": "고양이", "rom": "goyangi", "parts": "ㄱ+ㅗ • ㅇ+ㅑ+ㅇ • ㅇ+ㅣ", "khRead": "កូយ៉ាំងអ៊ី", "kh": "ឆ្មា"},
    {"cat": "សត្វ", "hangul": "강아지", "rom": "gangaji", "parts": "ㄱ+ㅏ+ㅇ • ㅇ+ㅏ • ㅈ+ㅣ", "khRead": "កាំងអាជី", "kh": "កូនឆ្កែ"},
    {"cat": "សត្វ", "hangul": "물고기", "rom": "mulgogi", "parts": "ㅁ+ㅜ+ㄹ • ㄱ+ㅗ • ㄱ+ㅣ", "khRead": "មុលកូគី", "kh": "ត្រី"},
    {"cat": "សត្វ", "hangul": "새", "rom": "sae", "parts": "ㅅ+ㅐ", "khRead": "សែ", "kh": "បក្សី / ចាប"},
    {"cat": "សត្វ", "hangul": "토끼", "rom": "tokki", "parts": "ㅌ+ㅗ • ㄲ+ㅣ", "khRead": "ថូគី", "kh": "ទន្សាយ"},
    # Colors & Nature
    {"cat": "ពណ៌ & ធម្មជាតិ", "hangul": "빨강", "rom": "ppalgang", "parts": "ㅃ+ㅏ+ㄹ • ㄱ+ㅏ+ㅇ", "khRead": "ប៉ាល់កាំង", "kh": "ពណ៌ក្រហម"},
    {"cat": "ពណ៌ & ធម្មជាតិ", "hangul": "파랑", "rom": "parang", "parts": "ㅍ+ㅏ • ㄹ+ㅏ+ㅇ", "khRead": "ផារ៉ាំង", "kh": "ពណ៌ខៀវ"},
    {"cat": "ពណ៌ & ធម្មជាតិ", "hangul": "해", "rom": "hae", "parts": "ㅎ+ㅐ", "khRead": "ហែ", "kh": "ព្រះអាទិត្យ"},
    {"cat": "ពណ៌ & ធម្មជាតិ", "hangul": "별", "rom": "byeol", "parts": "ㅂ+ㅕ+ㄹ", "khRead": "ព្យ៉ុល", "kh": "ផ្កាយ"},
    # Food & Drink
    {"cat": "អាហារ & ផ្លែឈើ", "hangul": "밥", "rom": "bap", "parts": "ㅂ+ㅏ+ㅂ", "khRead": "ប៉ាប់", "kh": "បាយ"},
    {"cat": "អាហារ & ផ្លែឈើ", "hangul": "물", "rom": "mul", "parts": "ㅁ+ㅜ+ㄹ", "khRead": "មុល", "kh": "ទឹក"},
    {"cat": "អាហារ & ផ្លែឈើ", "hangul": "사과", "rom": "sagwa", "parts": "ㅅ+ㅏ • ㄱ+ㅘ", "khRead": "សាក្វា", "kh": "ផ្លែប៉ោម"},
    {"cat": "អាហារ & ផ្លែឈើ", "hangul": "우유", "rom": "uyu", "parts": "ㅇ+ㅜ • ㅇ+ㅠ", "khRead": "អ៊ូយូ", "kh": "ទឹកដោះគោ"},
    {"cat": "អាហារ & ផ្លែឈើ", "hangul": "김치", "rom": "gimchi", "parts": "ㄱ+ㅣ+ㅁ • ㅊ+ㅣ", "khRead": "គីមឈី", "kh": "គីមឈី"},
]

KO_DAILY = [
    # Greetings
    {"topic": "សួរសុខទុក្ខ", "hangul": "안녕하세요!", "rom": "Annyeonghaseyo!", "khRead": "អាន់ញ៉ុងហាសេយ៉ូ!", "kh": "សួស្ដី! (គួរសម)", "grammar": "안녕 (សុខសាន្ត) + 하세요 (ទម្រង់គួរសម) — ប្រើបានគ្រប់ពេល"},
    {"topic": "សួរសុខទុក្ខ", "hangul": "감사합니다!", "rom": "Gamsahamnida!", "khRead": "កាំសាហាំនីតា!", "kh": "សូមអរគុណ! (ផ្លូវការ)", "grammar": "감사 (អរគុណ) + 합니다 (ទម្រង់គួរសមខ្ពស់)"},
    {"topic": "សួរសុខទុក្ខ", "hangul": "고마워요.", "rom": "Gomawoyo.", "khRead": "កូម៉ាវ៉យ៉ូ", "kh": "អរគុណច្រើន។ (ស្និទ្ធស្នាលគួរសម)", "grammar": "ប្រើជាមួយមិត្តភក្តិ ឬអ្នកជិតស្និទ្ធ"},
    {"topic": "សួរសុខទុក្ខ", "hangul": "죄송합니다.", "rom": "Joesonghamnida.", "khRead": "ឆ្វេសុងហាំនីតា", "kh": "សូមអភ័យទោស / សុំទោស។", "grammar": "ទម្រង់សុំទោសគួរសមបំផុត"},
    {"topic": "សួរសុខទុក្ខ", "hangul": "괜찮아요.", "rom": "Gwaenchanayo.", "khRead": "ក្វែនឆាណាយ៉ូ", "kh": "មិនអីទេ។", "grammar": "ប្រើឆ្លើយតបពេលគេសុំទោស ឬសួរថាសុខសប្បាយទេ"},
    {"topic": "សួរសុខទុក្ខ", "hangul": "네 / 아니요.", "rom": "Ne / Aniyo.", "khRead": "ណេ / អានីយ៉ូ", "kh": "បាទ-ចាស / ទេ។", "grammar": "네 (បាទ/ចាស) • 아니요 (ទេ)"},
    {"topic": "សួរសុខទុក្ខ", "hangul": "안녕히 계세요.", "rom": "Annyeonghi gyeseyo.", "khRead": "អាន់ញ៉ុងហ៊ី កេសេយ៉ូ", "kh": "លាហើយ (និយាយទៅអ្នកដែលនៅកន្លែង)។", "grammar": "계세요 (សូមនៅដោយសុខសាន្ត)"},
    # Introduction
    {"topic": "ណែនាំខ្លួន", "hangul": "잘 지냈어요?", "rom": "Jal jinaesseoyo?", "khRead": "ឆាល់ ជីណែសយ៉ូ?", "kh": "តើអ្នកសុខសប្បាយទេ?", "grammar": "잘 (ល្អ) + 지냈어요 (បានឆ្លងកាត់)"},
    {"topic": "ណែនាំខ្លួន", "hangul": "저는 캄보디아 사람이에요.", "rom": "Jeoneun Kambodia saramieyo.", "khRead": "ឆនឹន ខាំបូឌីអា សារ៉ាមអ៊ីអេយ៉ូ", "kh": "ខ្ញុំជាជនជាតិកម្ពុជា។", "grammar": "저는 (ខ្ញុំ) + 캄보디아 (កម្ពុជា) + 사람 (មនុស្ស) + 이에요 (ជា)"},
    {"topic": "ណែនាំខ្លួន", "hangul": "이름이 뭐예요?", "rom": "Ireumi mwoyeyo?", "khRead": "អ៊ីរឹមអ៊ី ម័រយ៉េយ៉ូ?", "kh": "តើអ្នកឈ្មោះអ្វី?", "grammar": "이름 (ឈ្មោះ) + 뭐예요 (ជាអ្វី)"},
    {"topic": "ណែនាំខ្លួន", "hangul": "만나서 반가워요.", "rom": "Mannaseo bangawoyo.", "khRead": "ម៉ាន់ណាស ប៉ាន់កាវ៉យ៉ូ", "kh": "រីករាយណាស់ដែលបានជួបអ្នក។", "grammar": "만나서 (បានជួប) + 반가워요 (រីករាយ)"},
    # Family & Kids
    {"topic": "គ្រួសារ & កូន", "hangul": "사랑해요!", "rom": "Saranghaeyo!", "khRead": "សារ៉ាំងហែយ៉ូ!", "kh": "ខ្ញុំស្រឡាញ់អ្នក!", "grammar": "사랑 (ក្តីស្រឡាញ់) + 해요 (ធ្វើ/មាន)"},
    {"topic": "គ្រួសារ & កូន", "hangul": "잘했어요!", "rom": "Jalhaesseoyo!", "khRead": "ឆាល់ហែសយ៉ូ!", "kh": "ពូកែណាស់! ធ្វើបានល្អណាស់!", "grammar": "ពាក្យសរសើរកូនពេលរៀនពូកែ"},
    {"topic": "គ្រួសារ & កូន", "hangul": "한국어를 공부해요.", "rom": "Hangugeoreul gongbuhaeyo.", "khRead": "ហាន់គុកអរឹល កុងពូហែយ៉ូ", "kh": "ខ្ញុំរៀនភាសាកូរ៉េ។", "grammar": "한국어 (ភាសាកូរ៉េ) + 를 (កម្មបទ) + 공부해요 (រៀន)"},
    {"topic": "គ្រួសារ & កូន", "hangul": "다시 말해 주세요.", "rom": "Dasi malhae juseyo.", "khRead": "តាស៊ី ម៉ាល់ហែ ជូសេយ៉ូ", "kh": "សូមនិយាយម្តងទៀត។", "grammar": "다시 (ម្តងទៀត) + 말해 주세요 (សូមនិយាយ)"},
    {"topic": "គ្រួសារ & កូន", "hangul": "이해했어요.", "rom": "Ihaehaesseoyo.", "khRead": "អ៊ីហែហែសយ៉ូ", "kh": "ខ្ញុំយល់ហើយ។", "grammar": "이해 (ការយល់) + 했어요 (អតីតកាល — ហើយ)"},
    # Dining
    {"topic": "ហូបអាហារ", "hangul": "배고파요.", "rom": "Baegopayo.", "khRead": "ប៉ែកូផាយ៉ូ", "kh": "ខ្ញុំឃ្លានហើយ។", "grammar": "배 (ពោះ) + 고파요 (ឃ្លាន)"},
    {"topic": "ហូបអាហារ", "hangul": "물 주세요.", "rom": "Mul juseyo.", "khRead": "មុល ជូសេយ៉ូ", "kh": "សូមទឹកមួយ។", "grammar": "물 (ទឹក) + 주세요 (សូមឱ្យ)"},
    {"topic": "ហូបអាហារ", "hangul": "정말 맛있어요!", "rom": "Jeongmal masisseoyo!", "khRead": "ឆុងម៉ាល់ ម៉ាស៊ីសយ៉ូ!", "kh": "ឆ្ងាញ់ខ្លាំងណាស់!", "grammar": "정말 (ពិតជា/ខ្លាំង) + 맛있어요 (ឆ្ងាញ់)"},
    {"topic": "ហូបអាហារ", "hangul": "잘 먹겠습니다!", "rom": "Jal meokgesseumnida!", "khRead": "ឆាល់ ម៉ុកកេតស៊ឹមនីតា!", "kh": "សូមអរគុណសម្រាប់អាហារ (និយាយមុនញ៉ាំ)!", "grammar": "វប្បធម៌គួរសមកូរ៉េ មុនចាប់ផ្ដើមញ៉ាំបាយ"},
    {"topic": "ហូបអាហារ", "hangul": "계산해 주세요.", "rom": "Gyesanhae juseyo.", "khRead": "កេសានហែ ជូសេយ៉ូ", "kh": "សូមគិតលុយផង។", "grammar": "계산 (គិតលុយ) + 해 주세요 (សូមជួយធ្វើ)"},
    # Shopping
    {"topic": "ទិញឥវ៉ាន់", "hangul": "이거 얼마예요?", "rom": "Igeo eolmayeyo?", "khRead": "អ៊ីក អុលម៉ាយ៉េយ៉ូ?", "kh": "មួយនេះតម្លៃប៉ុន្មាន?", "grammar": "이거 (មួយនេះ) + 얼마예요 (តម្លៃប៉ុន្មាន)"},
    {"topic": "ទិញឥវ៉ាន់", "hangul": "조금 깎아 주세요.", "rom": "Jogeum kkakka juseyo.", "khRead": "ឆូកឹម កាកា ជូសេយ៉ូ", "kh": "សូមចុះថ្លៃបន្តិចផង។", "grammar": "조금 (បន្តិច) + 깎아 주세요 (សូមបញ្ចុះតម្លៃ)"},
    {"topic": "ទិញឥវ៉ាន់", "hangul": "이거 주세요.", "rom": "Igeo juseyo.", "khRead": "អ៊ីក ជូសេយ៉ូ", "kh": "សូមយកមួយនេះ។", "grammar": "이거 (មួយនេះ) + 주세요 (សូមឱ្យ)"},
    # Travel & Work
    {"topic": "ដំណើរ & ការងារ", "hangul": "화장실이 어디예요?", "rom": "Hwajangsiri eodiyeyo?", "khRead": "ហ្វាចាំងស៊ីលអ៊ី អទីយ៉េយ៉ូ?", "kh": "តើបន្ទប់ទឹកនៅឯណា?", "grammar": "화장실 (បន្ទប់ទឹក) + 어디예요 (នៅឯណា)"},
    {"topic": "ដំណើរ & ការងារ", "hangul": "도와주세요!", "rom": "Dowajuseyo!", "khRead": "តូវ៉ាជូសេយ៉ូ!", "kh": "សូមជួយផង!", "grammar": "도와 (ជួយ) + 주세요 (សូម)"},
    {"topic": "ដំណើរ & ការងារ", "hangul": "지금 몇 시예요?", "rom": "Jigeum myeot siyeyo?", "khRead": "ជីកឹម ម្យ៉ត ស៊ីយ៉េយ៉ូ?", "kh": "ឥឡូវម៉ោងប៉ុន្មានហើយ?", "grammar": "지금 (ឥឡូវ) + 몇 시 (ម៉ោងប៉ុន្មាន)"},
    {"topic": "ដំណើរ & ការងារ", "hangul": "천천히 말해 주세요.", "rom": "Cheoncheonhi malhae juseyo.", "khRead": "ឆន់ឆន់ហ៊ី ម៉ាល់ហែ ជូសេយ៉ូ", "kh": "សូមនិយាយយឺតៗបន្តិច។", "grammar": "천천히 (យឺតៗ) + 말해 주세요 (សូមនិយាយ)"},
    {"topic": "ដំណើរ & ការងារ", "hangul": "화이팅!", "rom": "Hwaiting!", "khRead": "ហ្វាយធីង!", "kh": "ស៊ូៗឡើង!", "grammar": "ពាក្យលើកទឹកចិត្តពេញនិយមបំផុតនៅកូរ៉េ"},
    {"topic": "ដំណើរ & ការងារ", "hangul": "좋은 하루 보내세요!", "rom": "Joeun haru bonaeseyo!", "khRead": "ឆូអ៊ឹន ហារូ ប៉ូណែសេយ៉ូ!", "kh": "សូមមានថ្ងៃដ៏ល្អរីករាយ!", "grammar": "좋은 (ល្អ) + 하루 (មួយថ្ងៃ) + 보내세요 (សូមចំណាយពេល)"},
]

DATA = {
    "zh": {
        "initials": ZH_INITIALS,
        "finals": ZH_FINALS,
        "tones": ZH_TONES,
        "blends": ZH_BLENDS,
        "kidsWords": ZH_KIDS_WORDS,
        "daily": ZH_DAILY,
    },
    "ko": {
        "consonants": KO_CONSONANTS,
        "vowels": KO_VOWELS,
        "kidsWords": KO_KIDS_WORDS,
        "daily": KO_DAILY,
    },
}

DATA_OUT.write_text(json.dumps(DATA, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(f"Wrote {DATA_OUT} ({DATA_OUT.stat().st_size / 1024:.1f} KB)")

# Collect unique spoken strings per language for HD Opus audio generation
zh_texts = []
for x in ZH_INITIALS:
    zh_texts.extend([x["speak"], x["ex"]])
for x in ZH_FINALS:
    zh_texts.extend([x["speak"], x["ex"]])
for x in ZH_TONES:
    zh_texts.append(x["ex"])
for x in ZH_BLENDS:
    zh_texts.append(x["hanzi"])
for x in ZH_KIDS_WORDS:
    zh_texts.append(x["hanzi"])
for x in ZH_DAILY:
    zh_texts.append(x["hanzi"])
zh_texts = list(dict.fromkeys(t.strip() for t in zh_texts if t.strip()))

ko_texts = []
for x in KO_CONSONANTS:
    ko_texts.extend([x["speak"], x["ex"]])
for x in KO_VOWELS:
    ko_texts.extend([x["speak"], x["ex"]])
for x in KO_KIDS_WORDS:
    ko_texts.append(x["hangul"])
for x in KO_DAILY:
    ko_texts.append(x["hangul"])
ko_texts = list(dict.fromkeys(t.strip() for t in ko_texts if t.strip()))

print(f"Audio targets -> ZH: {len(zh_texts)} clips | KO: {len(ko_texts)} clips")


async def synth_one(text: str, voice: str, sem: asyncio.Semaphore, tmpdir: Path, idx: int):
    async with sem:
        mp3_path = tmpdir / f"c_{idx}.mp3"
        opus_path = tmpdir / f"c_{idx}.webm"
        proc = await asyncio.create_subprocess_exec(
            "edge-tts", "--voice", voice, "--text", text, "--write-media", str(mp3_path),
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()
        if proc.returncode != 0 or not mp3_path.exists() or mp3_path.stat().st_size == 0:
            return text, None
        proc2 = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-i", str(mp3_path),
            "-c:a", "libopus", "-b:a", "12k", "-vbr", "on",
            "-application", "voip", "-ar", "24000", "-ac", "1",
            str(opus_path),
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
        await proc2.wait()
        if proc2.returncode != 0 or not opus_path.exists():
            return text, None
        b64 = base64.b64encode(opus_path.read_bytes()).decode("ascii")
        try:
            mp3_path.unlink(missing_ok=True)
            opus_path.unlink(missing_ok=True)
        except Exception:
            pass
        return text, b64


async def generate_all():
    existing = {"zh": {}, "ko": {}}
    if AUDIO_OUT.exists():
        try:
            existing = json.loads(AUDIO_OUT.read_text(encoding="utf-8"))
        except Exception:
            pass
    sem = asyncio.Semaphore(8)
    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        zh_missing = [t for t in zh_texts if t not in existing.get("zh", {})]
        ko_missing = [t for t in ko_texts if t not in existing.get("ko", {})]
        tasks = []
        idx = 0
        for t in zh_missing:
            tasks.append(("zh", asyncio.create_task(synth_one(t, "zh-CN-XiaoxiaoNeural", sem, tmpdir, idx))))
            idx += 1
        for t in ko_missing:
            tasks.append(("ko", asyncio.create_task(synth_one(t, "ko-KR-SunHiNeural", sem, tmpdir, idx))))
            idx += 1
        done_zh = done_ko = fail = 0
        for lang, task in tasks:
            text, b64 = await task
            if b64:
                existing.setdefault(lang, {})[text] = b64
                if lang == "zh":
                    done_zh += 1
                else:
                    done_ko += 1
            else:
                fail += 1
        AUDIO_OUT.parent.mkdir(exist_ok=True)
        AUDIO_OUT.write_text(json.dumps(existing, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"Generated HD Opus audio -> ZH: {len(existing['zh'])} (+{done_zh}) | KO: {len(existing['ko'])} (+{done_ko}) | fails: {fail} | size: {AUDIO_OUT.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    asyncio.run(generate_all())
