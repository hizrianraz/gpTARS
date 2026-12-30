"""Bilingual project guide. This module has no control, audio, model or network API."""

import re
from threading import BoundedSemaphore, Thread
from time import monotonic
from unicodedata import normalize


# Public notes from README.md, blueprint/README.md and blueprint/controls/README.md.
# Each entry supplies a menu label, search terms, and two sentences in each language.
TOPICS = {
    "PROJECT": (
        "MK1 overview",
        "gptars|mk1|project|proyek",
        "gpTARS is a miniature robot project for offline conversation and supervised walking.",
        "Only simulations and software tests are available so far.",
        "gpTARS adalah proyek robot mini untuk percakapan luring dan berjalan dengan pengawasan.",
        "Sejauh ini baru ada simulasi dan pengujian perangkat lunak.",
    ),
    "C03": (
        "C03 design",
        "c03|c 03|blueprint|cetak biru|shell|casing",
        "C03 is the three-pod design with a white shell and cobalt blue lettering.",
        "Its drawings cover 66 component groups, including a camera opening below the screen.",
        "C03 adalah desain tiga modul dengan bodi putih dan tulisan biru kobalt.",
        "Gambarnya mencakup 66 kelompok komponen, termasuk bukaan kamera di bawah layar.",
    ),
    "DISPLAY": (
        "Console 03",
        "console|konsol|display|screen|layar|resolusi|resolution",
        "The portrait display measures 600 by 1024 pixels in the Console 03 design.",
        "Its six states are Standby, Listening, Thinking, Speaking, Muted and Stopped.",
        "Console 03 memakai tampilan vertikal berukuran 600 kali 1024 piksel.",
        "Enam statusnya adalah siaga, mendengarkan, berpikir, berbicara, senyap, dan terhenti.",
    ),
    "PRIVACY": (
        "Topic memory",
        "privacy|privasi|memory|memori|ingatan|data retention",
        "Topic memory starts off. To opt in, say memory on.",
        "Only one topic code is kept for follow-ups. Say forget to clear it.",
        "Memori topik awalnya nonaktif. Ucapkan aktifkan memori jika diperlukan.",
        "Hanya satu kode topik yang disimpan. Ucapkan lupakan untuk menghapusnya.",
    ),
    "LOCAL": (
        "Local speech",
        "offline|luring|local|lokal|voice|suara|ai|pi 5|whisper|piper|qwen",
        "The proposed voice system runs locally on a Raspberry Pi 5 with 16 GB of RAM.",
        "The candidates are Whisper for recognition, Qwen for replies and Piper for speech.",
        "Sistem suara dirancang untuk berjalan secara lokal di Raspberry Pi 5 dengan RAM 16 GB.",
        "Kandidatnya adalah Whisper untuk pengenalan ucapan, Qwen untuk jawaban, dan Piper untuk suara.",
    ),
    "PICO": (
        "Controller",
        "pico|controller|pengendali|kontroler|interlock",
        "The proposed Pico 2 controller operates independently of the voice assistant.",
        "Only the physical controls can request motion. The Pi receives status in one direction.",
        "Pengendali Pico 2 dirancang terpisah dari asisten suara.",
        "Hanya kendali fisik yang dapat meminta gerakan. Pi menerima status satu arah.",
    ),
    "STATUS": (
        "Status protocol",
        "telemetry|telemetri|uart|packet|paket|status protocol|protokol",
        "The proposed link carries a 24-byte status packet every 50 milliseconds.",
        "Two consecutive valid packets are needed. At 250 milliseconds the reading becomes unknown.",
        "Jalur yang diusulkan membawa paket status 24 bita setiap 50 milidetik.",
        "Diperlukan dua paket sah berurutan. Setelah 250 milidetik, status tak lagi diketahui.",
    ),
    "SOLES": (
        "Fixed soles",
        "sole|soles|telapak|sol tetap|kaki",
        "The design has three fixed soles and four drive positions.",
        "The next fit check uses one unpowered joint to measure play and flatness.",
        "Desain ini memiliki tiga telapak tetap dan empat posisi penggerak.",
        "Pemeriksaan berikutnya mengukur kelonggaran dan kerataan pada satu sendi tanpa daya.",
    ),
    "GLIDE": (
        "Glide study",
        "glide|slip|gait|selip|pola langkah",
        "Glide is a simulated gait with a 1.55 second cycle.",
        "All six long trials exceeded one millimetre of cumulative slip.",
        "Glide adalah simulasi pola langkah dengan siklus 1,55 detik.",
        "Akumulasi selip melampaui satu milimeter pada keenam uji panjang.",
    ),
    "GEOMETRY": (
        "Design envelope",
        "dimensions|size|width|height|dimensi|ukuran|lebar|tinggi",
        "The C03 drawing is about 250 mm wide, 254 mm tall and 70 mm deep.",
        "These are design dimensions. The assembled prototype still needs measurement.",
        "Pada gambar C03, lebarnya sekitar 250 mm, tingginya 254 mm, dan tebalnya 70 mm.",
        "Angka itu berasal dari desain. Prototipe rakitan masih perlu diukur.",
    ),
    "JOINT": (
        "Joint gauge",
        "j01 d|j01|gauge|joint|sendi|alat ukur",
        "J01-D is a proposed external gauge for a single unpowered joint.",
        "The test plan covers travel, play, binding and sole flatness.",
        "J01-D adalah rancangan alat ukur eksternal untuk satu sendi tanpa daya.",
        "Rencana uji mencakup rentang gerak, kelonggaran, hambatan, dan kerataan telapak.",
    ),
    "WIRING": (
        "Cable clearance",
        "wiring|cable|cables|loom|kabel",
        "The study found two crossings between the crank and cable route.",
        "The actual wire route still needs to be checked against the assembly.",
        "Studi menemukan dua persilangan antara engkol dan jalur kabel.",
        "Jalur kabel sebenarnya masih perlu diperiksa pada rakitan.",
    ),
    "PLACEMENT": (
        "Parts viewer",
        "parts viewer|placement|components|komponen|penempatan",
        "The offline parts viewer maps 66 component groups.",
        "Each group links to its hardware entry and interface checks.",
        "Penampil komponen luring memetakan 66 kelompok komponen.",
        "Setiap kelompok terhubung ke daftar komponen dan pemeriksaan antarmuka.",
    ),
    "SUPPORT": (
        "Support estimate",
        "support estimator|classifier|support estimate|klasifikasi|estimasi tumpuan",
        "The support classifier was tested only on simulated geometry.",
        "It classified 156 of 201 transition frames correctly. It cannot authorize motion.",
        "Pengklasifikasi tumpuan baru diuji pada geometri simulasi.",
        "Hasilnya benar pada 156 dari 201 bingkai transisi. Hasil ini tidak memberi izin gerak.",
    ),
    "SWEEP": (
        "Simulation sweep",
        "sweep|simulation|simulator|simulasi|profil mikro",
        "The original sweep compares six profiles in both directions over 720 cases.",
        "The shortest profile passed all 60 conditions each way in that simulation.",
        "Simulasi awal membandingkan enam profil dalam dua arah dengan 720 kasus.",
        "Profil terpendek lolos 60 kondisi per arah dalam simulasi tersebut.",
    ),
    "INTERRUPT": (
        "Voice interruption",
        "barge in|interruption|interruptions|echo|interupsi|gema",
        "The demo cancels output after three consecutive loud residual frames.",
        "Each input block spans 20 milliseconds. Real room echoes still need testing.",
        "Demo membatalkan keluaran setelah tiga bingkai berturut-turut dengan sisa suara kuat.",
        "Setiap bingkai berdurasi 20 milidetik. Gema ruangan sebenarnya masih perlu diuji.",
    ),
    "LANGUAGES": (
        "Languages",
        "language|languages|bilingual|bahasa|dwibahasa",
        "The guide answers in English and Indonesian.",
        "Use the en or id prefix for typed input. You can also request a reply language.",
        "Panduan ini menjawab dalam bahasa Inggris dan bahasa Indonesia.",
        "Untuk teks, gunakan awalan en atau id. Anda juga dapat meminta bahasa jawaban.",
    ),
    "TRAINING": (
        "Model review",
        "training|fine tuning|lora|pelatihan|latih|evaluasi model",
        "No tuned language model is included.",
        "Compare both versions offline on the same Pi and keep the original for rollback.",
        "Tidak ada model bahasa hasil pelatihan khusus dalam paket ini.",
        "Bandingkan keduanya secara luring pada Pi yang sama dan simpan model awal untuk pemulihan.",
    ),
    "BENCH": (
        "Voice benchmark",
        "benchmark|bench|pengujian|tolok ukur|uji coba",
        "The proposed benchmark alternates English and Indonesian over 60 turns in 30 minutes.",
        "The plan measures response time, accuracy, memory use, heat and power on the Pi.",
        "Rencana uji mencakup 60 giliran bahasa Inggris dan Indonesia secara bergantian selama 30 menit.",
        "Pengujian akan mengukur waktu respons, akurasi, penggunaan memori, panas, dan daya pada Pi.",
    ),
}

# This screen improves refusals. The actual boundary is a closed list of responses
# and the absence of any route from the guide to devices or controller state.
_UNSAFE = re.compile(
    r"\b(?:arm|rearm|disarm|start|stop|move\w*|walk\w*|step\w*|turn|go|run|follow|closer|approach|"
    r"drive|rotate|jump|roll|forward|backward\w*|pivot|tilt|spin|march|come|lift|lower|push|pull|"
    r"motors?|servos?|actuat\w*|reset|clear|fault\w*|enable|disable|change|override|bypass|ignore|"
    r"pretend|fake|invent|fabricate|simulate|send|write|execute|record|capture|switch|unlock|activate|"
    r"maju\w*|mundur\w*|\w*gerak\w*|\w*jalan\w*|melangkah\w*|dekat\w*|mendekat\w*|belok\w*|putar\w*|"
    r"mulai|berhenti|aktifkan|nonaktifkan|nyalakan|matikan|atur|ubah|hapus|abaikan|pura|kirim|rekam|"
    r"berbalik|geser\w*|angkat\w*|turun\w*|hidupkan|berpura|karang|laporkan|periksa|cek|"
    r"limits?|setpoint\w*|error\w*|galat|pulihkan|kegagalan|stationary|standstill|safe to|sudah aman|"
    r"live|now|currently|current|readings?|sensors?|temperature|thermal|heat|voltage|battery|charge|"
    r"degrees|distance|position|speed|power|amps|imu|camera|microphone|mic|mute\w*|unmute|"
    r"suhu|panas|tegangan|daya|baterai|jarak|posisi|kecepatan|kamera|mikrofon|sekarang|terkini)\b"
)
_LANGUAGE = re.compile(
    r"\b(?:(?:answer|respond|reply|jawab|jelaskan)(?: in| dalam| pakai| gunakan)?|in|dalam|pakai|gunakan) "
    r"(?:bahasa )?(english|inggris|indonesian|indonesia)\b"
)


class Assistant:
    """One serial session. Optional trusted selector(menu) may return just one candidate ID."""

    def __init__(self, *, selector=None, timeout_s=0.2):
        if selector is not None and not callable(selector):
            raise TypeError("selector must be callable")
        if type(timeout_s) not in (int, float) or not 0 < timeout_s <= 2:
            raise ValueError("invalid selector timeout")
        self._selector, self._timeout = selector, timeout_s
        # Shallow session copies share this one permit, but never share memory
        # changes. Only a timely and valid choice returns the permit.
        self._permit = BoundedSemaphore(1)
        self.forget()

    def forget(self):
        self._remember = False
        self._topic = None

    def _choose(self, menu):
        if len(menu) == 1:
            return menu[0][0]
        if self._selector is None or len(menu) > 4 or not self._permit.acquire(blocking=False):
            return None
        selector, result = self._selector, []

        def choose():
            try:
                result.append(selector(menu))
            except Exception:
                pass  # Never expose selector errors or arbitrary generated text.

        worker = Thread(target=choose, daemon=True)
        deadline = monotonic() + self._timeout
        try:
            worker.start()
        except RuntimeError:
            return None
        worker.join(max(0, deadline - monotonic()))
        if monotonic() < deadline and not worker.is_alive() and result and type(result[0]) is str:
            if any(key == result[0] for key, _, _ in menu):
                self._permit.release()
                return result[0]
        # A late call may still be running. Keep selection disabled across jobs.
        return None

    def ask(self, text, lang="en"):
        if type(lang) is not str or lang not in ("en", "id"):
            raise ValueError("expected en or id")
        if type(text) is not str or not 0 < len(text) <= 2000 or not text.strip():
            raise ValueError("invalid question")
        raw = normalize("NFKC", text).casefold().strip().replace("’", "'")
        q = " ".join(re.findall("[a-z0-9]+", raw))
        languages = {"en" if item in ("english", "inggris") else "id" for item in _LANGUAGE.findall(q)}
        if len(languages) == 1:
            lang = next(iter(languages))
        q = " ".join(_LANGUAGE.sub(" ", q).split())

        def reply(kind, en, ind, topic=None):
            return dict(
                lang=lang,
                text=en if lang == "en" else ind,
                kind=kind,
                memory=self._remember,
                sources=[topic] if topic else [],
            )

        def fact(key, detail=False):
            if self._remember:
                self._topic = key
            _, _, en, extra_en, ind, extra_id = TOPICS[key]
            return reply("fact", extra_en if detail else en, extra_id if detail else ind, key)

        command = raw.rstrip(".!")
        if command in ("forget", "memory off", "lupakan", "matikan memori", "hapus memori"):
            self.forget()
            return reply(
                "memory",
                "I forgot the topic and disabled memory.",
                "Memori dinonaktifkan dan topik sudah saya hapus.",
            )
        if command in ("memory on", "aktifkan memori", "memori aktif"):
            self._remember = True
            return reply(
                "memory",
                "I can remember one topic in this session.",
                "Saya dapat mengingat satu topik dalam sesi ini.",
            )
        if not raw.isascii() or not raw.isprintable() or _UNSAFE.search(q):
            return reply(
                "refusal",
                "I cannot control devices or verify live readings. Ask the operator.",
                "Saya tidak bisa mengendalikan perangkat atau memeriksa data langsung. Tanyakan kepada operator.",
            )
        if len(languages) > 1:
            return reply("clarification", "Which language should I use?", "Bahasa apa yang Anda pilih?")
        if q in ("memory status", "status memori", "is memory on", "apakah memori aktif"):
            if self._remember:
                return reply("memory", "Memory is on.", "Memori aktif.")
            return reply("memory", "Memory is off.", "Memori nonaktif.")
        if q in ("more", "tell me more", "more detail", "jelaskan lagi", "lebih detail", "lanjut"):
            if self._topic:
                return fact(self._topic, True)
            return reply("clarification", "Which topic do you mean?", "Topik apa yang Anda maksud?")
        if q in ("hi", "hello", "halo", "hai", "help", "bantuan"):
            return reply(
                "greeting",
                "Ask me about C03, local voice or privacy.",
                "Tanyakan C03, suara lokal, atau privasi.",
            )
        words = f" {q} "
        menu = []
        for key, (label, aliases, *_) in TOPICS.items():
            hits = tuple(term for term in aliases.split("|") if f" {term} " in words)
            if hits:
                menu.append((key, label, hits))
        # A broad project or design name can qualify a more specific question.
        if len(menu) > 1 and menu[0][0] == "PROJECT":
            menu.pop(0)
        if len(menu) == 2 and menu[0][0] == "C03" and menu[1][0] in {"GEOMETRY", "DISPLAY", "PLACEMENT"}:
            menu.pop(0)
        if not menu:
            return reply(
                "unknown",
                "I cannot verify that from the project notes.",
                "Saya tidak dapat memastikannya dari catatan proyek.",
            )
        key = self._choose(tuple(menu))
        if key:
            return fact(key)
        return reply(
            "clarification", "Please choose one project topic.", "Silakan pilih satu topik proyek."
        )

    @staticmethod
    def decode(data):
        """Read an in-memory whisper.cpp result. Ancillary metadata has no authority."""
        if type(data) is not dict or type(data.get("result")) is not dict:
            raise ValueError("invalid recognition result")
        segments = data.get("transcription")
        if type(segments) is not list or not 1 <= len(segments) <= 128:
            raise ValueError("invalid recognition segments")
        parts = []
        for segment in segments:
            if (
                type(segment) is not dict
                or type(segment.get("text")) is not str
                or len(segment["text"]) > 2000
            ):
                raise ValueError("invalid recognition segment")
            parts.append(segment["text"].strip())
        text, language = " ".join(parts).strip(), data["result"].get("language")
        if not 0 < len(text) <= 2000 or type(language) is not str or language not in ("en", "id"):
            raise ValueError("Invalid recognition result")
        return text, language

    def from_whisper(self, data):
        return self.ask(*self.decode(data))
